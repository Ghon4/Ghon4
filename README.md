<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
  <img src="assets/banner-light.svg" alt="Mohamed Ghoniem, Senior Software Engineer, Flutter & AI" width="100%">
</picture>

I build and ship production mobile apps end to end: Flutter first, with native iOS and Android where the platform calls for it, clean modular architecture, and release pipelines measured in minutes instead of days. Lately the same care goes into AI systems: retrieval that cites the sources behind an answer, an agent that cannot act without a person, and an on-device path that keeps the text on the phone.

[**Live site**](https://ghon4.github.io) &nbsp;·&nbsp; [**LinkedIn**](https://www.linkedin.com/in/mohamed-ghoniem/) &nbsp;·&nbsp; [**Email**](mailto:mohamed.maher.ghoniem@gmail.com)

## Stats

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/stats-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/stats-light.svg">
  <img src="assets/stats-light.svg" alt="7+ years, 10+ production apps, 1.1M+ combined downloads, 4.3 average rating from 20K+ reviews" width="100%">
</picture>

## Selected work

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/card-01-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/card-01-light.svg">
  <img src="assets/card-01-light.svg" alt="Ghon4.github.io, personal portfolio" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/card-02-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/card-02-light.svg">
  <img src="assets/card-02-light.svg" alt="Al Rajhi Takaful, insurance app: policies, claims and digital services" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/card-03-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/card-03-light.svg">
  <img src="assets/card-03-light.svg" alt="InGame, gamified football platform built for Openner.vc" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/card-04-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/card-04-light.svg">
  <img src="assets/card-04-light.svg" alt="Qoodz, dining discount network across the UAE" width="100%">
</picture>

Ten case studies, with the numbers behind each one: [ghon4.github.io](https://ghon4.github.io)

## AI systems

<a href="https://ghon4.github.io/ai-projects/work/on-device-summary/">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/card-05-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/card-05-light.svg">
  <img src="assets/card-05-light.svg" alt="On-device summary: an Android app that summarizes a note on the phone, with the cloud fallback off until you turn it on. 97 tests." width="100%">
</picture>
</a>

<a href="https://ghon4.github.io/ai-projects/work/document-chat-rag/">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/card-06-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/card-06-light.svg">
  <img src="assets/card-06-light.svg" alt="Document chat: a FastAPI and pgvector service that answers only from its documents, cites the chunks, or refuses. 53 of 53 eval questions passing." width="100%">
</picture>
</a>

<a href="https://ghon4.github.io/ai-projects/work/bounded-agent/">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/card-07-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/card-07-light.svg">
  <img src="assets/card-07-light.svg" alt="Bounded agent: a LangGraph agent behind an MCP tool server that drafts one GitHub issue and waits for approval. 8 injection attacks refused." width="100%">
</picture>
</a>

Three write-ups, each with the numbers behind it and what it is not: [ghon4.github.io/ai-projects](https://ghon4.github.io/ai-projects)

## Upstream

Fixes sent to the projects I build on.

- **LiveKit Flutter SDK**: permission changes in a call now reach every participant, and permissions that stay the same stay quiet. [Pull request #1338](https://github.com/livekit/client-sdk-flutter/pull/1338), merged.
- **flutter3d**: a Windows build stopped on a shader that was in the package, because the shader map was keyed by the separator the host's paths use. [Pull request #93](https://github.com/pleiondev/flutter3d/pull/93), open.
- **flutter3d**: pub.dev listed `pointer_lock` for macOS alone, so every package depending on it read as blocked on Android and iOS, where there is no pointer to capture. [Pull request #94](https://github.com/pleiondev/flutter3d/pull/94), open.
- **LeanCode Marionette**: the CLI now exits quietly when the program reading its output closes the pipe, instead of dying with an unhandled error. [Pull request #164](https://github.com/leancodepl/marionette_mcp/pull/164), open.
- **flutter_edge_ai**: a design proposal for a session that stays wedged after a generation fails, since the fix needs the session rebuilt. [Issue #882](https://github.com/DenisovAV/flutter_edge_ai/issues/882), no code yet.

## Stack

**Mobile.** Flutter 3, Dart 3, Kotlin / Java, Swift, and native platform channels where a plugin falls short: camera, NFC, payment SDKs.

**Architecture.** Clean Architecture, BLoC and Riverpod, offline-first storage (Hive, SQLite, Isar), white-label builds with Android flavors and iOS schemes.

**Quality and release.** CodeMagic, GitHub Actions and Fastlane pipelines that cut release time from two days to under 30 minutes. Firebase Auth, FCM and Crashlytics, Sentry, unit / widget / integration tests on every module.

**Backend and AI.** Python, FastAPI, PostgreSQL and pgvector on Neon, LangGraph, and MCP tool servers, with a Gemini free tier behind them. Each system ships with the thing that scores it: a 53-question eval, a test suite over the network boundary, or a set of scripted injection attacks.

**Arabic and RTL.** Arabic-native, with direct Gulf-market delivery and i18n / l10n shipped in every app above.

## Currently

Senior Software Engineer at **Al Rajhi Takaful** in Cairo, shipping policy, claims and digital-service modules in an insurance app with 1.1M+ downloads and 20K+ ratings. Open to senior Flutter and AI engineering roles, remote or relocating.
