# Mobile 프로젝트 가이드

## 카테고리 정의

iOS·Android 또는 크로스 플랫폼(Flutter·React Native·Expo·KMP) 모바일 앱 프로젝트. UI 비중이 매우 크고, 플랫폼별 빌드·배포·서명·심사 흐름이 있다.

## 감지 신호

- iOS Native: `*.xcodeproj` · `*.xcworkspace` · `Podfile` · `Package.swift` · `*.swift`/`*.m` 비중
- Android Native: `app/build.gradle*` · `AndroidManifest.xml` · `MainActivity.kt`/`.java`
- Flutter: `pubspec.yaml` + `lib/main.dart`
- React Native: `package.json` + `react-native` + `android/`·`ios/` 디렉토리
- Expo: `package.json` + `expo` + `app.json`/`app.config.*`
- KMP: `kotlin-multiplatform` 플러그인 + `shared/`·`androidMain`·`iosMain`
- 키워드: "앱"·"iOS"·"Android"·"네이티브"·"AppStore"·"PlayStore"

## 추천 스택 옵션 (B-3 질의 선택지)

- **플랫폼**: iOS · Android · Cross (Flutter/RN/Expo/KMP)
- **UI 프레임워크**:
  - iOS: SwiftUI · UIKit
  - Android: Jetpack Compose · XML View
  - Cross: Flutter (Material/Cupertino) · React Native · Expo (RN) · Kotlin Multiplatform UI
- **언어**: Swift · Kotlin · Dart · TypeScript (RN/Expo)
- **상태 관리**:
  - iOS: SwiftUI `@State`/`@Observable` · TCA
  - Android: ViewModel + Flow/StateFlow · Compose state
  - Flutter: Riverpod · Bloc · Provider
  - RN: Zustand · Redux Toolkit · Jotai
- **네이비게이션**: NavigationStack(SwiftUI) · Navigation Compose · go_router(Flutter) · React Navigation
- **데이터/네트워킹**: URLSession + async/await · Retrofit · Ktor · Dio (Flutter) · TanStack Query (RN)
- **로컬 저장**: Core Data · SwiftData · Room · DataStore · Drift (Flutter) · MMKV · AsyncStorage
- **테스트**:
  - iOS: XCTest · Quick/Nimble · UI Testing
  - Android: JUnit · Espresso · Compose UI testing
  - Flutter: `flutter test` · integration_test
  - RN: Jest · Detox · Maestro
- **배포 채널**: App Store Connect · TestFlight · Play Console · Internal/Closed/Open testing · Firebase App Distribution

## CLAUDE.md CRITICAL 규칙 후보 (B-1 질의 보조)

- **아키텍처**
  - "UI 코드는 상태에서 파생. 직접 UI 변형(view·widget mutation) 최소화."
  - "네트워크/디스크 I/O는 main thread 금지. 비동기 처리(async/await · suspend · Future)."
  - "Feature 단위 폴더 구성 — `Features/<Feature>/` 안에 view·viewmodel·model 묶음."
- **개발 프로세스**
  - "디자인 토큰(DESIGN.md)을 시스템(SwiftUI Theme · Compose MaterialTheme · ThemeData) 한 곳에서 매핑."
  - "접근성 — VoiceOver/TalkBack 라벨, 동적 폰트 크기, 색상 대비 점검."
  - "버전·빌드 번호 자동화 — Fastlane · Gradle·Tuist script."
- **금지 사항**
  - "API 키·시크릿을 앱 번들에 하드코딩 금지 — 빌드 시 주입 또는 서버 사이드."
  - "사용자 데이터를 평문 저장 금지 — Keychain/EncryptedSharedPreferences 사용."
  - "동기 네트워크 호출로 main thread 차단 금지 (ANR/UI hang)."

## step.md AC 권장 커맨드

```bash
# iOS (Xcode)
xcodebuild -workspace App.xcworkspace -scheme App -destination 'platform=iOS Simulator,name=iPhone 16' test
swiftlint
swiftformat --lint .

# Android (Gradle)
./gradlew lint detekt test
./gradlew assembleDebug
./gradlew connectedAndroidTest    # 디바이스/에뮬레이터 필요

# Flutter
flutter analyze && flutter test && flutter build apk --debug
# 또는 ios: flutter build ios --debug

# React Native / Expo
npm run lint && npm test
npx expo prebuild --no-install    # native 코드 동기화 (Expo)
# 또는 react-native: bundle install && cd ios && pod install
```

## 산출물 디렉토리 권장

- iOS: `App/` · `App/Features/<Feature>/` · `App/Resources/`
- Android: `app/src/main/java/<pkg>/feature/` · `app/src/main/res/`
- Flutter: `lib/features/<Feature>/` · `lib/core/` · `assets/`
- RN/Expo: `src/screens/` · `src/components/` · `src/lib/`
- 공통: `tests/` 또는 `<platform>UnitTest/` · `<platform>UITest/`
- 배포 설정: `fastlane/` · `eas.json` (Expo) · `Tuist/Project.swift`

## DESIGN.md 활성화

**yes** — UI 비중이 가장 큰 카테고리. 톤앤매너 5종 + 보조 5종 모두 권장. 추가로 플랫폼별 가이드라인(Human Interface Guidelines · Material 3)과의 정합도 명시.

## E 게이트 추가 확인

- 빌드 타깃 (Debug·Release / Internal·Beta·Prod flavor)
- 코드 서명 (provisioning profile · keystore) 준비 여부
- 마이그레이션(Core Data·Room 스키마) 변경 시 사용자 데이터 호환성
- 권한(Permission) 변경 — Privacy manifest / Info.plist / AndroidManifest 갱신 여부
- 푸시·딥링크·인앱구매 등 외부 서비스 의존성 step에 포함되면 사전 점검

## 카테고리 특화 보안·운영 체크리스트

- App Transport Security(iOS) / Network Security Config(Android) — HTTP 차단
- Keychain · EncryptedSharedPreferences로 시크릿 저장
- 인앱 결제 검증은 서버 측에서 (영수증 검증)
- 코드 난독화·문자열 보호 (R8 · Swift Strip) — 필요 시
- 분석·크래시 리포팅 동의 처리 (GDPR·국내 ATT)
- 백그라운드 작업 — 배터리/네트워크 절약
- 접근성·다국어 — RTL 레이아웃·다국어 폰트 fallback
- 다크/라이트 모드 토큰 일관성 + 동적 폰트 크기
