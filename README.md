# Tempo for Android

## Build the APK on your PC (Android Studio)
1. Install **Android Studio** (developer.android.com/studio) and **Python 3.11** (python.org, tick "Add to PATH").
2. In Android Studio: File > Open > choose this folder. Wait for "Gradle sync" to finish (first time is slow).
3. Menu: **Build > Build Bundle(s) / APK(s) > Build APK(s)**.
4. Click "locate" in the popup. The file is `app/build/outputs/apk/debug/app-debug.apk`.
5. Send it to your phone, open it, and allow "install unknown apps" when asked.

## Or build it online with no installs (GitHub)
1. Create a free GitHub repo and upload everything in this folder (including the hidden .github folder).
2. Open the Actions tab > Build APK > Run workflow.
3. When it finishes, download the **Tempo-apk** artifact and unzip it.
