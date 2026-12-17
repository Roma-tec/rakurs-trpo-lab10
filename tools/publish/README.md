# GitHub: восстановить историю и выгрузить работу

## Windows

Нужны **Git for Windows** и **GitHub CLI**, установленные самостоятельно с [git-scm.com](https://git-scm.com/download/win) и [cli.github.com](https://cli.github.com/). Открой PowerShell в распакованном архиве; замени имя аккаунта. Скрипты ничего не скачивают и никогда не требуют присылать ключ или токен.

1. Восстанови репозиторий в **новую, ещё не созданную папку**. Главный ZIP — это доставка, а Git bundle — объект с историей. Копирование файлов или загрузка ZIP через браузер историю не перенесёт.

   ```powershell
   .\tools\publish\Restore-Lab.ps1 -Bundle .\Rakurs-Lab10.bundle -Destination .\Rakurs-restored
   git -C .\Rakurs-restored log --oneline -12
   ```

2. Проверь результат и настройки:

   ```powershell
   .\tools\publish\Publish-GitHub.ps1 -LocalRepo .\Rakurs-restored -Repo YOUR_LOGIN/rakurs-trpo-lab10
   ```

   Это **dry run**: печатает путь, коммит, ветку `main` и будущий адрес PRIVATE, не авторизуется, не делает запросов на GitHub. Проверь титульный лист и документы на персональные данные. В истории уже есть реальные коммиты этапов; их имена и даты не переписываются.

3. Войди через официальный GitHub CLI:

   ```powershell
   .\tools\publish\Auth-GitHub.ps1
   ```

   Подтверди вход в браузере GitHub. Не вставляй пароль, device code, ключ SSH или токен в чат, файл, аргументы команды либо иное окно. Если `gh` предложит ещё и глобальную настройку Git, она не нужна для этого скрипта. Если CLI сообщает о хранении токена открытым текстом вместо системного хранилища, остановись и выполни `gh auth logout --hostname github.com`; разберись с настройками хранилища перед повторным входом. Уже выполненный безопасный вход под правильным аккаунтом можно переиспользовать.

4. После проверки адреса:

   ```powershell
   .\tools\publish\Publish-GitHub.ps1 -LocalRepo .\Rakurs-restored -Repo YOUR_LOGIN/rakurs-trpo-lab10 -Apply
   ```

   Подтверждение — **набрать** `CREATE PRIVATE YOUR_LOGIN/rakurs-trpo-lab10`; адрес должен совпасть точно. Учётка должна совпадать с владельцем. Создаётся новый пустой приватный репозиторий, затем скрипт повторно проверяет его владельца/видимость и отсутствие ссылок, выполняет обычный push `main` и сверяет hash. Существующий репозиторий, чужую организацию, грязную папку или публичное назначение скрипт не принимает. Ссылку на работу передавай только тем, кому нужен доступ; сама по себе приватность не обезличивает документы.

   Если после создания произошла ошибка, **репозиторий может остаться пустым**, но скрипт не меняет его настройки и не удаляет. Проверь состояние вручную; пользуйся новым именем при повторном запуске. Ошибка после push означает, что удалённую ветку нужно проверить, а не форсировать push.

Нельзя запускать чужие PowerShell-скрипты вслепую. Если Windows блокирует запуск именно скачанного файла, сначала прочти его; если доверяешь и правила ПК это допускают, используй `Unblock-File -LiteralPath .\tools\publish\Имя.ps1` только для выбранного файла. Не меняй глобально ExecutionPolicy.

## Bash

Проверка истории без аккаунта и сети:

```bash
bash tools/publish/Verify-Bundle.sh ./Rakurs-Lab10.bundle
```

Ручное восстановление новой папки:

```bash
test ! -e ./Rakurs-restored && git -c core.hooksPath=/dev/null clone --template= --branch main --single-branch -- "$PWD/Rakurs-Lab10.bundle" ./Rakurs-restored &&
  git -C ./Rakurs-restored remote remove origin
```

На Linux/macOS для публикации прочти тот же PowerShell-сценарий (`pwsh -File tools/publish/Publish-GitHub.ps1 ...` при установленном PowerShell). Bash-проверка выше лишь клонирует bundle и выполняет push на **временный локальный bare remote**. Она не имеет отношения к аккаунту GitHub и не публикует данные.

## Проверки и источники

Проверка Git: `git bundle verify`, клон, `fsck`, локальный bare remote, совпадение `refs/heads/main` и полного списка коммитов. Никаких внешних push в тесте. Для воспроизводимости эти скрипты не импортируют локальные шаблоны и не запускают Git-хуки; проверяй персональные сведения и содержимое перед подтверждением. Скрипты PowerShell подготовлены для Git for Windows / Windows PowerShell 5.1 или PowerShell 7; выполнение в реальном PowerShell и браузерный вход на аккаунте в этой среде не проверялись. Документацию CLI сверяли с установленным справочником: [gh auth login](https://cli.github.com/manual/gh_auth_login), [gh repo create](https://cli.github.com/manual/gh_repo_create), [gh api](https://cli.github.com/manual/gh_api).
