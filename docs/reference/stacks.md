# Stacks reference

This page specifies the 16 built-in stack names recognised by `technical.stacks` and `subprojects.<id>.stack` in `pmo/config.yaml`, the files each stack is detected by, and the contract for custom stack files. Framework-specific file locations live inside each stack file under [`skills/pmo-docs/references/stacks/`](../../skills/pmo-docs/references/stacks/) and are not duplicated here.

## Shipped stacks (16)

Each stack name maps to `skills/pmo-docs/references/stacks/<name>.md`.

| Stack | Name | Detected by | Stack file |
| --- | --- | --- | --- |
| Android (Kotlin) | `android-kotlin` | `build.gradle` / `build.gradle.kts` with `com.android.application` or `com.android.library` and Kotlin sources | [`android-kotlin.md`](../../skills/pmo-docs/references/stacks/android-kotlin.md) |
| Angular | `angular` | `angular.json` or `package.json` with `@angular/core` | [`angular.md`](../../skills/pmo-docs/references/stacks/angular.md) |
| ASP.NET Core | `aspnet-core` | `*.csproj` with `Microsoft.AspNetCore.App` or `Microsoft.AspNetCore` | [`aspnet-core.md`](../../skills/pmo-docs/references/stacks/aspnet-core.md) |
| Django | `django` | `manage.py`, or `requirements.txt` / `pyproject.toml` containing `django` | [`django.md`](../../skills/pmo-docs/references/stacks/django.md) |
| Express | `express` | `package.json` with `express` | [`express.md`](../../skills/pmo-docs/references/stacks/express.md) |
| FastAPI (and Flask) | `fastapi` | `pyproject.toml`, `requirements.txt` or `Pipfile` containing `fastapi` or `flask` | [`fastapi.md`](../../skills/pmo-docs/references/stacks/fastapi.md) |
| Flutter | `flutter` | `pubspec.yaml` with `flutter` | [`flutter.md`](../../skills/pmo-docs/references/stacks/flutter.md) |
| Go | `go` | `go.mod` (with `net/http` handlers or routers such as Gin, Chi, Echo or Fiber) | [`go.md`](../../skills/pmo-docs/references/stacks/go.md) |
| iOS (Swift) | `ios-swift` | `*.xcodeproj`, `*.xcworkspace` or `Package.swift` with SwiftUI or UIKit targets | [`ios-swift.md`](../../skills/pmo-docs/references/stacks/ios-swift.md) |
| Laravel | `laravel` | `composer.json` with `laravel/framework`, or `artisan` at repo root | [`laravel.md`](../../skills/pmo-docs/references/stacks/laravel.md) |
| NestJS | `nestjs` | `package.json` with `@nestjs/core`, or `nest-cli.json` | [`nestjs.md`](../../skills/pmo-docs/references/stacks/nestjs.md) |
| Next.js | `nextjs` | `package.json` with `next` | [`nextjs.md`](../../skills/pmo-docs/references/stacks/nextjs.md) |
| Nuxt | `nuxt` | `package.json` with `nuxt`, or `nuxt.config.{ts,js,mjs}` | [`nuxt.md`](../../skills/pmo-docs/references/stacks/nuxt.md) |
| Ruby on Rails | `rails` | `Gemfile` with `rails`, or `config/routes.rb` with `bin/rails` | [`rails.md`](../../skills/pmo-docs/references/stacks/rails.md) |
| React Native | `react-native` | `package.json` with `react-native` or `expo` | [`react-native.md`](../../skills/pmo-docs/references/stacks/react-native.md) |
| Spring Boot | `spring-boot` | `pom.xml` with `spring-boot-starter` or `build.gradle` with `org.springframework.boot` | [`spring-boot.md`](../../skills/pmo-docs/references/stacks/spring-boot.md) |

Example (`pmo/config.yaml`):

```yaml
technical:
  stacks: [nextjs, fastapi]
```

## Project stack files and overrides

- **Location:** `<paths.playbooks>/stacks/<stack>.md` (default `pmo/playbooks/stacks/<stack>.md`).
- **Lookup:** a project stack file replaces a shipped stack file of the same name as a whole.
- **Required front matter:** `playbook_version: 1` (plus `based_on: stacks/<stack>@<version>` when overriding a shipped file so `docs_audit.py` detects drift).
- **Required six `##` headings:**
  1. `## Routes, pages or screens`
  2. `## Data models`
  3. `## Permissions and auth`
  4. `## Config and environments`
  5. `## Tests`
  6. `## List the API live`
- **Execution constraint:** the agent reads source files and does not run project commands or live API listing commands without explicit user confirmation.

## Related

- How-to: [How to draft technical documents from code](../how-to/draft-technical-documents.md), [How to override templates, playbooks and extend pmo-docs](../how-to/override-templates-and-extend-pmo.md)
- Explanation: [About safety, consent and data](../explanation/safety-and-data.md)
- Sibling reference: [Configuration reference](configuration.md), [`extend.md`](../../skills/pmo-docs/references/extend.md), [`draft-technical.md`](../../skills/pmo-docs/references/draft-technical.md)
