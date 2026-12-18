import AppKit
import SwiftUI

struct HUDView: View {
    @ObservedObject var brain: BrainClient
    @ObservedObject var voice: VoiceManager
    weak var panel: NSPanel?

    private let providers = ["gemini", "openai", "anthropic", "ollama", "openrouter", "deepseek"]

    var body: some View {
        TimelineView(.animation) { timeline in
            let t = timeline.date.timeIntervalSinceReferenceDate
            let speed: Double = voice.isListening ? 2.2 : (brain.isRunning ? 3.0 : 0.65)
            let angle = Angle.degrees((t * speed * 60).truncatingRemainder(dividingBy: 360))
            let pulse = 1.0 + 0.045 * sin(t * (voice.isListening ? 5.0 : 2.2))

            ZStack {
                // Soft outer ambient bloom
                Circle()
                    .stroke(
                        AngularGradient(gradient: Gradient(colors: ringColors), center: .center),
                        lineWidth: voice.isListening || brain.isRunning ? 7 : 5
                    )
                    .frame(width: 58, height: 58)
                    .rotationEffect(angle)
                    .blur(radius: 7)
                    .opacity(0.75)
                    .scaleEffect(pulse)

                // Crisp revolving AI light ring
                Circle()
                    .stroke(
                        AngularGradient(gradient: Gradient(colors: ringColors), center: .center),
                        lineWidth: voice.isListening || brain.isRunning ? 3.2 : 2.2
                    )
                    .frame(width: 58, height: 58)
                    .rotationEffect(angle)
                    .scaleEffect(pulse)

                // Subtle transparent inner core light (see-through to desktop)
                Circle()
                    .fill(
                        RadialGradient(
                            colors: [coreColor.opacity(voice.isListening || brain.isRunning ? 0.24 : 0.10), .clear],
                            center: .center,
                            startRadius: 2,
                            endRadius: 28
                        )
                    )
                    .frame(width: 54, height: 54)

                // Compact Safety Gate pill (only when confirmation is required)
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
                    .offset(y: 42)
                }
            }
            .frame(width: 104, height: 104)
            .background(Color.clear)
            .contentShape(Circle())
            .gesture(
                DragGesture(minimumDistance: 3, coordinateSpace: .global)
                    .onChanged { value in
                        guard let panel else { return }
                        var frame = panel.frame
                        frame.origin.x += value.translation.width
                        frame.origin.y -= value.translation.height
                        panel.setFrameOrigin(frame.origin)
                    }
            )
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

    private var coreColor: Color {
        if voice.isListening { return .red }
        if brain.isRunning { return .cyan }
        return .orange
    }

    private var ringColors: [Color] {
        if voice.isListening {
            return [.red, .orange, .pink, .purple.opacity(0.6), .clear, .red]
        }
        if brain.isRunning {
            return [.cyan, .mint, .blue, .orange, .clear, .cyan]
        }
        return [.orange, .yellow, .indigo.opacity(0.7), .clear, .orange]
    }
}
