import SwiftUI

struct HUDView: View {
    @ObservedObject var brain: BrainClient
    @ObservedObject var voice: VoiceManager

    private let providers = ["gemini", "openai", "anthropic", "ollama", "openrouter", "deepseek"]

    var body: some View {
        ZStack {
            // Outer AI Light Aura
            Circle()
                .strokeBorder(
                    AngularGradient(
                        gradient: Gradient(colors: auraColors),
                        center: .center
                    ),
                    lineWidth: voice.isListening || brain.isRunning ? 3.5 : 2.0
                )
                .frame(width: 68, height: 68)
                .shadow(color: primaryGlow.opacity(0.65), radius: voice.isListening || brain.isRunning ? 14 : 8)
                .scaleEffect(voice.isListening ? 1.08 : 1.0)
                .animation(.easeInOut(duration: 0.7).repeatForever(autoreverses: true), value: voice.isListening)

            // Translucent Glass Core (see-through to desktop behind)
            Circle()
                .fill(.ultraThinMaterial.opacity(0.45))
                .frame(width: 62, height: 62)
                .overlay(
                    Circle()
                        .fill(
                            RadialGradient(
                                colors: [primaryGlow.opacity(0.28), Color.clear],
                                center: .center,
                                startRadius: 4,
                                endRadius: 32
                            )
                        )
                )

            // Rishi Agastya Yogi Emblem
            Text("🧘🏽‍♂️")
                .font(.system(size: 28))
                .shadow(color: primaryGlow.opacity(0.5), radius: 6)

            // Tiny connection indicator dot
            Circle()
                .fill(brain.isConnected ? Color.green : Color.red)
                .frame(width: 7, height: 7)
                .offset(x: 22, y: 22)

            // Compact Safety Gate pill (only shown when confirmation is required)
            if let confirm = brain.pendingConfirmation {
                VStack(spacing: 4) {
                    Text(confirm.reason)
                        .font(.system(size: 9, weight: .medium))
                        .lineLimit(1)
                    HStack(spacing: 6) {
                        Button("Deny") { brain.respondConfirmation(approved: false) }
                            .buttonStyle(.bordered)
                            .controlSize(.mini)
                        Button("Allow") { brain.respondConfirmation(approved: true) }
                            .buttonStyle(.borderedProminent)
                            .tint(.orange)
                            .controlSize(.mini)
                    }
                }
                .padding(6)
                .background(.ultraThinMaterial)
                .clipShape(RoundedRectangle(cornerRadius: 8))
                .offset(y: 44)
            }
        }
        .frame(width: 110, height: 110)
        .background(Color.clear)
        .contentShape(Circle())
        .onTapGesture {
            if brain.isRunning {
                brain.stopTask()
            } else {
                voice.toggleListening()
            }
        }
        .contextMenu {
            Section("Agastya (अगस्त्य) · \(brain.selectedMode.uppercased())") {
                Button(voice.isListening ? "Stop Listening" : "Listen (⌥Space)") {
                    voice.toggleListening()
                }
                if brain.isRunning {
                    Button("Stop Execution (Esc×2)") {
                        brain.stopTask()
                    }
                }
            }
            Section("Mode") {
                Button("Drive (Live)") { brain.selectedMode = "drive" }
                Button("Guide (Highlight)") { brain.selectedMode = "guide" }
                Button("Dry-Run (Simulate)") { brain.selectedMode = "dry_run" }
            }
            Section("Model Provider") {
                ForEach(providers, id: \.self) { p in
                    Button(p.capitalized + (brain.providerName == p ? " ✓" : "")) {
                        brain.switchProvider(p)
                    }
                }
            }
            Section {
                Toggle("Hands-Free Auto-Run", isOn: $brain.handsFreeMode)
                Button("Quit Agastya") {
                    NSApp.terminate(nil)
                }
            }
        }
        .onAppear {
            voice.setAutoSubmit(brain.handsFreeMode)
            voice.onAutoSubmit = { spoken in
                brain.promptText = spoken
                brain.sendGoal(spoken, mode: brain.selectedMode)
            }
        }
        .onChange(of: brain.handsFreeMode) { _, newVal in
            voice.setAutoSubmit(newVal)
        }
    }

    private var primaryGlow: Color {
        if voice.isListening { return .red }
        if brain.isRunning { return .cyan }
        return .orange
    }

    private var auraColors: [Color] {
        if voice.isListening {
            return [.red, .orange, .pink, .red]
        }
        if brain.isRunning {
            return [.cyan, .orange, .yellow, .mint, .cyan]
        }
        return [.orange, .yellow, .orange.opacity(0.6), .orange]
    }
}
