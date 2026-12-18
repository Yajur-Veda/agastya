import AppKit
import Foundation

struct CapturedScreen: Sendable {
    let imageBase64: String
    let width: Int
    let height: Int
    let activeApp: String
    let activeWindow: String
}

enum ScreenCapture {
    @MainActor
    static func captureMainDisplay(maxWidth: CGFloat = 1440, quality: CGFloat = 0.75) -> CapturedScreen? {
        let frontApp = NSWorkspace.shared.frontmostApplication
        let appName = frontApp?.localizedName ?? "Unknown"
        let screenSize = NSScreen.main?.frame.size ?? CGSize(width: 1440, height: 900)

        let tmpURL = FileManager.default.temporaryDirectory
            .appendingPathComponent("agastya_cap_\(UUID().uuidString).jpg")
        defer { try? FileManager.default.removeItem(at: tmpURL) }

        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
        proc.arguments = ["-x", "-C", "-t", "jpg", tmpURL.path]
        do {
            try proc.run()
            proc.waitUntilExit()
        } catch {
            return nil
        }

        guard let data = try? Data(contentsOf: tmpURL),
              let image = NSImage(data: data) else {
            return nil
        }

        let targetData: Data
        if image.size.width > maxWidth, let resized = resizeJPEG(image: image, maxWidth: maxWidth, quality: quality) {
            targetData = resized
        } else {
            targetData = data
        }

        return CapturedScreen(
            imageBase64: targetData.base64EncodedString(),
            width: Int(screenSize.width),
            height: Int(screenSize.height),
            activeApp: appName,
            activeWindow: ""
        )
    }

    private static func resizeJPEG(image: NSImage, maxWidth: CGFloat, quality: CGFloat) -> Data? {
        let ratio = maxWidth / image.size.width
        let newSize = CGSize(width: maxWidth, height: image.size.height * ratio)
        let rep = NSBitmapImageRep(
            bitmapDataPlanes: nil,
            pixelsWide: Int(newSize.width),
            pixelsHigh: Int(newSize.height),
            bitsPerSample: 8,
            samplesPerPixel: 4,
            hasAlpha: true,
            isPlanar: false,
            colorSpaceName: .deviceRGB,
            bytesPerRow: 0,
            bitsPerPixel: 0
        )
        guard let bitmap = rep else { return nil }
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
        image.draw(in: CGRect(origin: .zero, size: newSize))
        NSGraphicsContext.restoreGraphicsState()
        return bitmap.representation(using: .jpeg, properties: [.compressionFactor: quality])
    }
}
