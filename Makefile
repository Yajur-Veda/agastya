.PHONY: setup app serve test clean

setup:
	uv sync --extra dev

app:
	cd macos && swift build -c release
	@mkdir -p build/Agastya.app/Contents/MacOS build/Agastya.app/Contents/Resources
	@cp macos/.build/release/AgastyaApp build/Agastya.app/Contents/MacOS/AgastyaApp
	@printf '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0">\n<dict>\n\t<key>CFBundleExecutable</key><string>AgastyaApp</string>\n\t<key>CFBundleIdentifier</key><string>dev.agastya.app</string>\n\t<key>CFBundleName</key><string>Agastya</string>\n\t<key>CFBundleVersion</key><string>0.1.0</string>\n\t<key>LSUIElement</key><true/>\n\t<key>NSMicrophoneUsageDescription</key><string>Agastya uses your microphone for voice commands.</string>\n\t<key>NSSpeechRecognitionUsageDescription</key><string>Agastya transcribes your voice commands locally.</string>\n</dict>\n</plist>\n' > build/Agastya.app/Contents/Info.plist
	@echo "Built build/Agastya.app"

serve:
	uv run agastya serve

test:
	uv run pytest -v

clean:
	rm -rf build macos/.build .pytest_cache
