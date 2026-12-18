import AppKit
import SwiftUI

struct HUDView: View {
    @ObservedObject var brain: BrainClient
    @ObservedObject var voice: VoiceManager
    weak var panel: NSPanel?

    private let providers = ["gemini", "openai", "anthropic", "ollama", "openrouter", "deepseek"]

    var body: some View {
        TimelineView(.animation(minimumInterval: 1.0 / 30.0)) { timeline in
            let t = timeline.date.timeIntervalSinceReferenceDate
            let speed: Double = voice.isListening ? 2.4 : (brain.isRunning ? 3.2 : 1.0)

            ZStack {
                Canvas { ctx, size in
                    let center = CGPoint(x: size.width / 2, y: size.height / 2)
                    let outerR = min(size.width, size.height) * 0.43
                    let innerR = outerR * 0.56
                    let palette = statePalette

                    // 1. Outer translucent glass bubble rim + iridescent highlight
                    let outerRect = CGRect(
                        x: center.x - outerR,
                        y: center.y - outerR,
                        width: outerR * 2,
                        height: outerR * 2
                    )
                    ctx.fill(
                        Path(ellipseIn: outerRect),
                        with: .radialGradient(
                            Gradient(colors: [
                                palette.core.opacity(0.06),
                                palette.mid.opacity(0.10),
                                Color.white.opacity(0.16)
                            ]),
                            center: center,
                            startRadius: innerR * 0.6,
                            endRadius: outerR
                        )
                    )
                    ctx.stroke(
                        Path(ellipseIn: outerRect),
                        with: .linearGradient(
                            Gradient(colors: [
                                Color.white.opacity(0.75),
                                palette.core.opacity(0.45),
                                palette.accent.opacity(0.55),
                                Color.white.opacity(0.65)
                            ]),
                            startPoint: CGPoint(x: outerRect.minX, y: outerRect.minY),
                            endPoint: CGPoint(x: outerRect.maxX, y: outerRect.maxY)
                        ),
                        lineWidth: 1.4
                    )

                    // Top-left glass specular crescent
                    var spec = Path()
                    spec.addArc(
                        center: center,
                        radius: outerR * 0.88,
                        startAngle: .degrees(205),
                        endAngle: .degrees(265),
                        clockwise: false
                    )
                    ctx.stroke(spec, with: .color(.white.opacity(0.45)), style: StrokeStyle(lineWidth: 2.2, lineCap: .round))

                    // 2. Revolving HUD tick-mark & dashed reticle ring
                    let hudR = outerR * 0.80
                    let hudAngle = t * 0.35 * speed
                    for i in 0..<48 {
                        let a = hudAngle + Double(i) * (.pi * 2 / 48)
                        let isMajor = i % 12 == 0
                        let len = isMajor ? 5.0 : 2.2
                        let p1 = CGPoint(x: center.x + cos(a) * (hudR - len), y: center.y + sin(a) * (hudR - len))
                        let p2 = CGPoint(x: center.x + cos(a) * hudR, y: center.y + sin(a) * hudR)
                        var tick = Path()
                        tick.move(to: p1)
                        tick.addLine(to: p2)
                        ctx.stroke(
                            tick,
                            with: .color(Color.white.opacity(isMajor ? 0.65 : 0.28)),
                            lineWidth: isMajor ? 1.2 : 0.7
                        )
                    }

                    // 3. Tilted equatorial orbital ellipses with moving nodes
                    for ringIdx in 0..<2 {
                        let tilt = (ringIdx == 0 ? 0.22 : -0.18) + sin(t * 0.5 * speed) * 0.05
                        let rx = outerR * (ringIdx == 0 ? 0.94 : 0.84)
                        let ry = outerR * (ringIdx == 0 ? 0.24 : 0.16)
                        var orbit = Path()
                        for step in 0...60 {
                            let theta = Double(step) * (.pi * 2 / 60)
                            let lx = cos(theta) * rx
                            let ly = sin(theta) * ry
                            let rxp = lx * cos(tilt) - ly * sin(tilt)
                            let ryp = lx * sin(tilt) + ly * cos(tilt)
                            let pt = CGPoint(x: center.x + rxp, y: center.y + ryp)
                            if step == 0 { orbit.move(to: pt) } else { orbit.addLine(to: pt) }
                        }
                        ctx.stroke(
                            orbit,
                            with: .color(Color.white.opacity(ringIdx == 0 ? 0.35 : 0.22)),
                            style: StrokeStyle(lineWidth: 0.8, dash: ringIdx == 1 ? [3, 3] : [])
                        )

                        // Moving orbital node
                        let nodeTheta = t * (ringIdx == 0 ? 1.1 : -0.85) * speed
                        let nlx = cos(nodeTheta) * rx
                        let nly = sin(nodeTheta) * ry
                        let npt = CGPoint(
                            x: center.x + nlx * cos(tilt) - nly * sin(tilt),
                            y: center.y + nlx * sin(tilt) + nly * cos(tilt)
                        )
                        ctx.fill(
                            Path(ellipseIn: CGRect(x: npt.x - 2, y: npt.y - 2, width: 4, height: 4)),
                            with: .color(.white.opacity(0.9))
                        )
                    }

                    // 4. Inner luminous plasma core
                    let coreRect = CGRect(
                        x: center.x - innerR,
                        y: center.y - innerR,
                        width: innerR * 2,
                        height: innerR * 2
                    )
                    ctx.fill(
                        Path(ellipseIn: coreRect),
                        with: .radialGradient(
                            Gradient(colors: [
                                Color.white.opacity(0.75),
                                palette.core.opacity(0.65),
                                palette.mid.opacity(0.38),
                                palette.accent.opacity(0.18),
                                Color.clear
                            ]),
                            center: center,
                            startRadius: 1,
                            endRadius: innerR * 1.15
                        )
                    )

                    // 5. Undulating flowing plasma ribbons inside the core
                    for waveIdx in 0..<3 {
                        var wave = Path()
                        let baseRot = t * (waveIdx % 2 == 0 ? 1.15 : -0.95) * speed + Double(waveIdx) * 1.2
                        let lobes = Double(3 + waveIdx)
                        for s in 0...72 {
                            let theta = Double(s) * (.pi * 2 / 72)
                            let amp = innerR * (0.14 + 0.04 * sin(t * 2.0 + Double(waveIdx)))
                            let r = innerR * (0.72 + 0.08 * Double(waveIdx)) + sin(theta * lobes + baseRot) * amp
                            let pt = CGPoint(x: center.x + cos(theta) * r, y: center.y + sin(theta) * r)
                            if s == 0 { wave.move(to: pt) } else { wave.addLine(to: pt) }
                        }
                        wave.closeSubpath()
                        let ribbonColor = waveIdx == 0 ? palette.core : (waveIdx == 1 ? palette.accent : .white)
                        ctx.stroke(wave, with: .color(ribbonColor.opacity(0.62)), lineWidth: 1.3)
                    }

                    // 6. Neural constellation nodes + filaments inside the core
                    var nodes: [CGPoint] = []
                    for n in 0..<6 {
                        let na = t * 0.7 * speed * (n % 2 == 0 ? 1 : -1) + Double(n) * (.pi / 3)
                        let nr = innerR * (0.35 + 0.25 * sin(t * 1.3 + Double(n)))
                        nodes.append(CGPoint(x: center.x + cos(na) * nr, y: center.y + sin(na) * nr))
                    }
                    for i in 0..<nodes.count {
                        let next = nodes[(i + 1) % nodes.count]
                        var link = Path()
                        link.move(to: nodes[i])
                        link.addLine(to: next)
                        ctx.stroke(link, with: .color(Color.white.opacity(0.32)), lineWidth: 0.7)
                        ctx.fill(
                            Path(ellipseIn: CGRect(x: nodes[i].x - 1.5, y: nodes[i].y - 1.5, width: 3, height: 3)),
                            with: .color(Color.white.opacity(0.92))
                        )
                    }
                }
                .frame(width: 104, height: 104)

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
                                .tint(.cyan)
                                .controlSize(.mini)
                        }
                    }
                    .padding(6)
                    .background(.ultraThinMaterial)
                    .clipShape(RoundedRectangle(cornerRadius: 8))
                    .offset(y: 44)
                }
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

    private var statePalette: (core: Color, mid: Color, accent: Color) {
        if voice.isListening {
            return (
                core: Color(red: 1.0, green: 0.35, blue: 0.45),
                mid: Color(red: 0.95, green: 0.25, blue: 0.65),
                accent: Color(red: 1.0, green: 0.65, blue: 0.30)
            )
        }
        if brain.isRunning {
            return (
                core: Color(red: 0.30, green: 0.92, blue: 1.0),
                mid: Color(red: 0.35, green: 0.55, blue: 1.0),
                accent: Color(red: 0.65, green: 0.95, blue: 0.80)
            )
        }
        return (
            core: Color(red: 0.45, green: 0.84, blue: 1.0),
            mid: Color(red: 0.55, green: 0.62, blue: 0.98),
            accent: Color(red: 0.82, green: 0.70, blue: 0.98)
        )
    }
}
