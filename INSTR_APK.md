# Standoff 2 0.12.0 (130) — локальный тест на Windows

Команды выполняй в PowerShell из корня проекта. Сервер уже собран. APK подготовлен до подписи. Оригиналы оставлены без изменений.

## 1. Сервер

Запусти в отдельном окне и оставь его открытым до конца теста.

```powershell
.\bin\server.exe
```

Ожидаемая строка — `CrystalProject started at 0.0.0.0:2222`. Остановка через Ctrl+C. Сервер слушает все интерфейсы. Для BlueStacks используй IPv4 активного адаптера Windows из ipconfig. Сейчас это 192.168.0.103. Если адрес изменился, пересобери APK. Не открывай порт на роутере.

Для повторной сборки после правок используй локальные Crystal 1.22.3 (экспериментальная сборка Windows GNU), LLVM-MinGW и protobuf.cr 2.3.1 из lib/protobuf. Готовый protos/structs.pb.cr уже есть, protoc для этой сборки не нужен.

```powershell
$env:CC = "clang"
$env:CRYSTAL_CACHE_DIR = "$PWD\.cache"
$env:Path = "$PWD\bin;$PWD\mingw\bin;$env:Path"
crystal build main.cr -o bin/server.exe
```

## 2. Что изменено в APK

В этой сборке Unity IL2CPP есть библиотеки ARM64 и ARMv7. README рекомендует менять host при вызове ClientService.Connect(string host, int port). Подготовленная копия проверяет более простую гипотезу — клиент берёт адрес из строкового литерала msk.standoff2.com. Связь литерала с вызовом Connect и фактический порт клиента пока не подтверждены.

Скрипт prepare_apk.py сверяет SHA-256 оригинала, находит единственную запись в таблице строк assets/bin/Data/Managed/Metadata/global-metadata.dat версии 24, меняет адрес на 192.168.0.103 (или значение --host) и обновляет длину строки без сдвига остальных данных. Порт остаётся исходным. Скрипт удаляет старую подпись при перепаковке и проверяет CRC архива. Для повторного создания local-unsigned.apk выполни

```powershell
python .\prepare_apk.py --host 192.168.0.103
```

Файл [GP] Standoff 2 (0.12.0).apk должен лежать рядом со скриптом. OBB содержит ресурсы. Для этой замены его менять не требуется.

## 3. Подпись тестовой копии

Понадобятся JDK 17 с keytool и Android SDK с Platform-Tools и Build-Tools 35.0.0. Их можно установить через Android Studio и SDK Manager. Укажи свой путь к SDK и версию Build-Tools, если они отличаются. Команды ниже выполняй в одном окне.

```powershell
$sdk = "$env:LOCALAPPDATA\Android\Sdk"
$bt = "$sdk\build-tools\35.0.0"
$adb = "$sdk\platform-tools\adb.exe"
& "$bt\zipalign.exe" -f -P 16 -v 4 local-unsigned.apk local-aligned.apk
if (!(Test-Path local.jks)) {
    keytool -genkeypair -keystore local.jks -alias localtest -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=Local Test"
}
& "$bt\apksigner.bat" sign --ks local.jks --ks-key-alias localtest --out local.apk local-aligned.apk
& "$bt\apksigner.bat" verify --verbose local.apk
```

Сохрани ключ и пароль для обновлений. При ошибке любого шага остановись до её исправления.

## 4. Сборка в GitHub Actions вместо локальной подписи

1. Помести .github/workflows/build.yml и prepare_apk.py в основную ветку своего приватного репозитория. Не добавляй APK, OBB и ключ в Git.
2. В Settings → Secrets and variables → Actions создай Repository secret APK_URL с прямой HTTPS-ссылкой на скачивание оригинального APK без интерактивного входа. Подойдёт временная подписанная ссылка на свой файл. Обнови её после истечения срока. SHA-256 проверяется скриптом при каждой сборке.
3. Для обновлений без переустановки задай APK_KEYSTORE_PASSWORD и APK_KEYSTORE_BASE64. Нужен тестовый ключ localtest из раздела 3 с одинаковыми паролями хранилища и ключа. Для копирования Base64 в буфер PowerShell выполни команду ниже. Без APK_KEYSTORE_BASE64 каждая сборка создаёт новый временный ключ.
   
   ```powershell
   [Convert]::ToBase64String([IO.File]::ReadAllBytes((Resolve-Path .\local.jks).Path)) | Set-Clipboard
   ```

4. Открой Actions → BlueStacks APK → Run workflow. Проверь поле host. Введи только IPv4, без порта. После успешной сборки скачай архив BlueStacks-130 из Artifacts и распакуй BlueStacks.apk. Кэш Android Build Tools восстанавливается до сборки и сохраняется при первом успешном запуске. В него не входят APK и ключи.

## 5. Проверка в BlueStacks на этом ПК

Запусти сервер. В BlueStacks включи Android Debug Bridge в расширенных настройках. Подставь показанный порт вместо 5555. Для команд нужен adb из Android SDK Platform-Tools. Положи BlueStacks.apk в корень проекта. При локальной подписи замени его имя на local.apk.

```powershell
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
$device = "127.0.0.1:5555"
& $adb connect $device
& $adb -s $device shell "toybox nc -w 3 192.168.0.103 2222 < /dev/null"
& $adb -s $device install -r BlueStacks.apk
& $adb -s $device shell mkdir -p /sdcard/Android/obb/com.axlebolt.standoff2
& $adb -s $device push main.130.com.axlebolt.standoff2.obb /sdcard/Android/obb/com.axlebolt.standoff2/
```

Команда nc проверяет только доступность TCP. Если она поддерживается, в консоли сервера появится Connected. Если nc отсутствует, переходи к проверке игрой. При несовпадении подписей используй чистый экземпляр BlueStacks, чтобы сохранить данные старой установки.

После успешной установки и копирования OBB открой игру. Ищи новое Connected и затем Received в консоли. Если TCP доступен, но игра не подключается, вероятно, нужно уточнить фактический host и port в ClientService.Connect. Сервер содержит заглушки, полноценный игровой процесс не реализован.

Если прямой TCP недоступен, проверь адрес Windows и правила брандмауэра для bin\server.exe. Запасной вариант — пересобери с host 127.0.0.1 и выполни в том же окне PowerShell перенаправление через ADB, если экземпляр его поддерживает.

```powershell
& $adb -s $device reverse tcp:2222 tcp:2222
& $adb -s $device reverse --list
```

После теста убери перенаправление командой `& $adb -s $device reverse --remove tcp:2222` и выключи ADB в BlueStacks.