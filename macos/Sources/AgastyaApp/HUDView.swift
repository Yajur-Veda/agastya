import SwiftUI

struct HUDView: View {
    @ObservedObject var brain: BrainClient
    @ObservedObject var voice: VoiceManager

    private let providers = ["gemini", "openai", "anthropic", "ollama", "openrouter", "deepseek"]

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            headerBar

            Picker("Mode", selection: $brain.selectedMode) {
                Text("Dry-Run").tag("dry_run")
                Text("Guide").tag("guide")
                Text("Drive").tag("drive")
            }
            .pickerStyle(.segmented)

            inputRow

            if let err = voice.errorMessage {
                Text(err)
                    .font(.caption)
                    .foregroundStyle(.red)
            }

            if let confirm = brain.pendingConfirmation {
                confirmationCard(confirm)
            }

            logSection

            HStack {
                Toggle("Hands-Free Voice", isOn: $brain.handsFreeMode)
                    .toggleStyle(.switch)
                    .controlSize(.mini)
                    .font(.caption)
                Spacer()
                Text("⌥Space mic · Esc×2 halt")
                    .font(.caption2)
                    .foregroundStyle(.tertiary)
            }

            HStack {
                Text(brain.statusText)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .lineLimit(1)
                Spacer()
            }
        }
        .padding(14)
        .frame(width: 390, height: 460)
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
        .onChange(of: voice.transcript) { _, newValue in
            if !newValue.isEmpty {
                brain.promptText = newValue
            }
        }
    }

    private var headerBar: some View {
        HStack(spacing: 8) {
            Image(systemName: "paperplane.fill")
                .foregroundStyle(.orange)
            VStack(alignment: .leading, spacing: 1) {
                Text("Agastya  अगस्त्य")
                    .font(.headline)
                HStack(spacing: 5) {
                    Circle()
                        .fill(brain.isConnected ? Color.green : Color.red)
                        .frame(width: 7, height: 7)
                    Text(brain.isConnected ? "Brain online" : "Brain offline")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
            }
            Spacer()
            Picker("Model", selection: Binding(
                get: { brain.providerName },
                set: { brain.switchProvider($0) }
            )) {
                ForEach(providers, id: \.self) { p in
                    Text(p.capitalized).tag(p)
                }
            }
            .labelsHidden()
            .frame(width: 115)
        }
    }

    private var inputRow: some View {
        HStack(spacing: 8) {
            TextField("Tell Agastya what to do...", text: $brain.promptText)
                .textFieldStyle(.roundedBorder)
                .onSubmit {
                    submitPrompt()
                }

            Button {
                voice.toggleListening()
            } label: {
                Image(systemName: voice.isListening ? "mic.fill" : "mic")
                    .foregroundStyle(voice.isListening ? .red : .primary)
            }
            .buttonStyle(.bordered)
            .help("Toggle voice input")

            if brain.isRunning {
                Button {
                    brain.stopTask()
                } label: {
                    Image(systemName: "stop.fill")
                        .foregroundStyle(.red)
                }
                .buttonStyle(.borderedProminent)
                .tint(.red.opacity(0.2))
                .help("Stop execution")
            } else {
                Button {
                    submitPrompt()
                } label: {
                    Image(systemName: "arrow.up.circle.fill")
                }
                .buttonStyle(.borderedProminent)
                .tint(.orange)
                .disabled(brain.promptText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
        }
    }

    private func confirmationCard(_ confirm: PendingConfirmation) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Image(systemName: "exclamationmark.shield.fill")
                    .foregroundStyle(.orange)
                Text("Safety Gate (\(confirm.riskLevel.uppercased()))")
                    .font(.subheadline.bold())
            }
            Text("\(confirm.actionType): \(confirm.reason)")
                .font(.caption)
            HStack {
                Button("Deny") {
                    brain.respondConfirmation(approved: false)
                }
                .buttonStyle(.bordered)
                Spacer()
                Button("Approve Action") {
                    brain.respondConfirmation(approved: true)
                }
                .buttonStyle(.borderedProminent)
                .tint(.orange)
            }
        }
        .padding(10)
        .background(Color.orange.opacity(0.12))
        .clipShape(RoundedRectangle(cornerRadius: 8))
    }

    private var logSection: some View {
        ScrollView {
            LazyVStack(alignment: .leading, spacing: 8) {
                if brain.logs.isEmpty {
                    Text("Ready. Choose Dry-Run, Guide, or Drive and speak or type a command.")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .padding(.top, 24)
                        .frame(maxWidth: .infinity, alignment: .center)
                } else {
                    ForEach(brain.logs) { entry in
                        VStack(alignment: .leading, spacing: 2) {
                            HStack {
                                Text("Step \(entry.step) · \(entry.actionType)")
                                    .font(.caption.bold())
                                Spacer()
                            }
                            Text(entry.outcome)
                                .font(.caption)
                            if !entry.reason.isEmpty {
                                Text(entry.reason)
                                    .font(.caption2)
                                    .foregroundStyle(.secondary)
                            }
                        }
                        .padding(8)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .background(Color.primary.opacity(0.05))
                        .clipShape(RoundedRectangle(cornerRadius: 6))
                    }
                }
            }
        }
        .frame(maxHeight: .infinity)
    }

    private func submitPrompt() {
        let goal = brain.promptText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !goal.isEmpty else { return }
        if voice.isListening {
            voice.stopListening()
        }
        brain.sendGoal(goal, mode: brain.selectedMode)
    }
}
