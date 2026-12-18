import AppKit
import SwiftUI

@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    private var statusItem: NSStatusItem!
    private var popover: NSPopover!
    private let brain = BrainClient()
    private let voice = VoiceManager()
    private var lastEscTime: Date?

    func applicationDidFinishLaunching(_ notification: Notification) {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        if let button = statusItem.button {
            button.image = NSImage(systemSymbolName: "paperplane.fill", accessibilityDescription: "Agastya")
            button.action = #selector(togglePopover)
            button.target = self
        }

        popover = NSPopover()
        popover.behavior = .transient
        popover.contentViewController = NSHostingController(
            rootView: HUDView(brain: brain, voice: voice)
        )

        brain.connect()
        installKillSwitch()
    }

    @objc private func togglePopover() {
        guard let button = statusItem.button else { return }
        if popover.isShown {
            popover.performClose(nil)
        } else {
            popover.show(relativeTo: button.bounds, of: button, preferredEdge: .minY)
            NSApp.activate(ignoringOtherApps: true)
        }
    }

    private func installKillSwitch() {
        NSEvent.addGlobalMonitorForEvents(matching: .keyDown) { [weak self] event in
            guard event.keyCode == 53 else { return } // Esc key
            Task { @MainActor [weak self] in
                guard let self else { return }
                let now = Date()
                if let prev = self.lastEscTime, now.timeIntervalSince(prev) < 0.6 {
                    self.brain.stopTask()
                    self.lastEscTime = nil
                } else {
                    self.lastEscTime = now
                }
            }
        }
    }
}
