import AppKit
import CoreGraphics
import Foundation

struct ActionPayload: Sendable {
    let type: String
    let x: Double?
    let y: Double?
    let normalized: Bool
    let text: String?
    let keys: [String]
    let dx: Double
    let dy: Double
    let seconds: Double
    let reason: String
    let submit: Bool
}

enum InputExecutor {
    @MainActor
    static func execute(action: ActionPayload, mode: String) -> String {
        if mode == "dry_run" {
            return "[DRY-RUN] \(action.type): \(action.reason)"
        }

        let bounds = NSScreen.main?.frame ?? CGRect(x: 0, y: 0, width: 1440, height: 900)
        let px = resolveX(action.x, normalized: action.normalized, width: bounds.width)
        let py = resolveY(action.y, normalized: action.normalized, height: bounds.height)

        if mode == "guide" {
            showGuideRing(at: CGPoint(x: px, y: bounds.height - py))
            return "[GUIDE] Target (\(Int(px)), \(Int(py))) — \(action.reason)"
        }

        switch action.type {
        case "open_app":
            if let appName = action.text, !appName.isEmpty {
                let proc = Process()
                proc.executableURL = URL(fileURLWithPath: "/usr/bin/open")
                proc.arguments = ["-a", appName]
                try? proc.run()
                return "Opened \(appName)"
            }
            return "Missing app name"

        case "move":
            postMouse(.mouseMoved, point: CGPoint(x: px, y: py), button: .left)
            return "Moved to (\(Int(px)), \(Int(py)))"

        case "click":
            postMouse(.mouseMoved, point: CGPoint(x: px, y: py), button: .left)
            postMouse(.leftMouseDown, point: CGPoint(x: px, y: py), button: .left)
            postMouse(.leftMouseUp, point: CGPoint(x: px, y: py), button: .left)
            return "Clicked (\(Int(px)), \(Int(py)))"

        case "double_click":
            let pt = CGPoint(x: px, y: py)
            postMouse(.mouseMoved, point: pt, button: .left)
            for clickState in Int64(1)...Int64(2) {
                if let down = CGEvent(mouseEventSource: nil, mouseType: .leftMouseDown, mouseCursorPosition: pt, mouseButton: .left),
                   let up = CGEvent(mouseEventSource: nil, mouseType: .leftMouseUp, mouseCursorPosition: pt, mouseButton: .left) {
                    down.setIntegerValueField(.mouseEventClickState, value: clickState)
                    up.setIntegerValueField(.mouseEventClickState, value: clickState)
                    down.post(tap: .cghidEventTap)
                    up.post(tap: .cghidEventTap)
                }
            }
            return "Double-clicked (\(Int(px)), \(Int(py)))"

        case "right_click":
            let pt = CGPoint(x: px, y: py)
            postMouse(.mouseMoved, point: pt, button: .right)
            postMouse(.rightMouseDown, point: pt, button: .right)
            postMouse(.rightMouseUp, point: pt, button: .right)
            return "Right-clicked (\(Int(px)), \(Int(py)))"

        case "type":
            if let text = action.text {
                typeText(text)
                if action.submit {
                    pressHotkey(["return"])
                }
                return "Typed \(text.count) chars" + (action.submit ? " + Return" : "")
            }
            return "Nothing to type"

        case "hotkey":
            pressHotkey(action.keys)
            return "Hotkey \(action.keys.joined(separator: "+"))"

        case "scroll":
            if let ev = CGEvent(
                scrollWheelEvent2Source: nil,
                units: .pixel,
                wheelCount: 2,
                wheel1: Int32(action.dy),
                wheel2: Int32(action.dx),
                wheel3: 0
            ) {
                ev.post(tap: .cghidEventTap)
            }
            return "Scrolled (\(Int(action.dx)), \(Int(action.dy)))"

        case "wait":
            Thread.sleep(forTimeInterval: min(max(action.seconds, 0.1), 5.0))
            return "Waited \(action.seconds)s"

        default:
            return "Completed \(action.type)"
        }
    }

    private static func resolveX(_ x: Double?, normalized: Bool, width: CGFloat) -> CGFloat {
        let val = x ?? 0.5
        return normalized ? CGFloat(val) * width : CGFloat(val)
    }

    private static func resolveY(_ y: Double?, normalized: Bool, height: CGFloat) -> CGFloat {
        let val = y ?? 0.5
        return normalized ? CGFloat(val) * height : CGFloat(val)
    }

    private static func postMouse(_ type: CGEventType, point: CGPoint, button: CGMouseButton) {
        if let ev = CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: point, mouseButton: button) {
            ev.post(tap: .cghidEventTap)
        }
    }

    private static func typeText(_ text: String) {
        let units = Array(text.utf16)
        var idx = 0
        while idx < units.count {
            let end = min(idx + 20, units.count)
            var slice = Array(units[idx..<end])
            if let down = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: true),
               let up = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: false) {
                down.keyboardSetUnicodeString(stringLength: slice.count, unicodeString: &slice)
                up.keyboardSetUnicodeString(stringLength: slice.count, unicodeString: &slice)
                down.post(tap: .cghidEventTap)
                up.post(tap: .cghidEventTap)
            }
            idx = end
        }
    }

    private static func pressHotkey(_ keys: [String]) {
        var flags: CGEventFlags = []
        var keyCode: CGKeyCode?
        let map: [String: CGKeyCode] = [
            "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9,
            "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19,
            "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "9": 25, "7": 26, "-": 27, "8": 28,
            "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34, "p": 35, "return": 36,
            "enter": 36, "l": 37, "j": 38, "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43,
            "/": 44, "n": 45, "m": 46, ".": 47, "tab": 48, "space": 49, "`": 50,
            "backspace": 51, "delete": 51, "esc": 53, "escape": 53,
            "left": 123, "right": 124, "down": 125, "up": 126
        ]
        for raw in keys {
            let low = raw.lowercased().trimmingCharacters(in: .whitespaces)
            switch low {
            case "cmd", "command": flags.insert(.maskCommand)
            case "shift": flags.insert(.maskShift)
            case "ctrl", "control": flags.insert(.maskControl)
            case "alt", "option": flags.insert(.maskAlternate)
            default:
                if let mapped = map[low] {
                    keyCode = mapped
                }
            }
        }
        guard let code = keyCode else { return }
        if let down = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: true),
           let up = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: false) {
            down.flags = flags
            up.flags = flags
            down.post(tap: .cghidEventTap)
            up.post(tap: .cghidEventTap)
        }
    }

    @MainActor
    private static func showGuideRing(at point: CGPoint) {
        let size: CGFloat = 64
        let frame = CGRect(x: point.x - size / 2, y: point.y - size / 2, width: size, height: size)
        let win = NSWindow(contentRect: frame, styleMask: [.borderless], backing: .buffered, defer: false)
        win.isOpaque = false
        win.backgroundColor = .clear
        win.level = .floating
        win.ignoresMouseEvents = true

        let ring = NSView(frame: CGRect(origin: .zero, size: CGSize(width: size, height: size)))
        ring.wantsLayer = true
        ring.layer?.cornerRadius = size / 2
        ring.layer?.borderWidth = 4
        ring.layer?.borderColor = NSColor.systemOrange.cgColor
        ring.layer?.backgroundColor = NSColor.systemOrange.withAlphaComponent(0.18).cgColor
        win.contentView = ring
        win.orderFrontRegardless()

        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) {
            win.close()
        }
    }
}
