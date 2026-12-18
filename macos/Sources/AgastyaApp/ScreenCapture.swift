import AppKit
import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

struct CapturedScreen: Sendable {
    let imageBase64: String
    let width: Int
    let height: Int
    let activeApp: String
    let activeWindow: String
}

enum ScreenCapture {
    @MainActor
    static func captureMainDisplay(maxWidth: CGFloat = 960, quality: CGFloat = 0.55) -> CapturedScreen? {
        let frontApp = NSWorkspace.shared.frontmostApplication
        let appName = frontApp?.localizedName ?? "Unknown"
        let screenSize = NSScreen.main?.frame.size ?? CGSize(width: 1440, height: 900)

        if let cgImage = CGDisplayCreateImage(CGMainDisplayID()) {
            let targetImage: CGImage
            let origW = CGFloat(cgImage.width)
            let origH = CGFloat(cgImage.height)
            if origW > maxWidth {
                let newW = Int(maxWidth)
                let newH = Int(origH * (maxWidth / origW))
                if let ctx = CGContext(
                    data: nil,
                    width: newW,
                    height: newH,
                    bitsPerComponent: 8,
                    bytesPerRow: 0,
                    space: CGColorSpaceCreateDeviceRGB(),
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
                ) {
                    ctx.interpolationQuality = .medium
                    ctx.draw(cgImage, in: CGRect(x: 0, y: 0, width: newW, height: newH))
                    targetImage = ctx.makeImage() ?? cgImage
                } else {
                    targetImage = cgImage
                }
            } else {
                targetImage = cgImage
            }

            let data = NSMutableData()
            if let dest = CGImageDestinationCreateWithData(data, UTType.jpeg.identifier as CFString, 1, nil) {
                let props = [kCGImageDestinationLossyCompressionQuality: quality] as CFDictionary
                CGImageDestinationAddImage(dest, targetImage, props)
                if CGImageDestinationFinalize(dest) {
                    return CapturedScreen(
                        imageBase64: (data as Data).base64EncodedString(),
                        width: Int(screenSize.width),
                        height: Int(screenSize.height),
                        activeApp: appName,
                        activeWindow: ""
                    )
                }
            }
        }

        // Fallback to /usr/sbin/screencapture if CGDisplayCreateImage is unavailable or blocked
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
        guard let data = try? Data(contentsOf: tmpURL) else {
            return nil
        }
        return CapturedScreen(
            imageBase64: data.base64EncodedString(),
            width: Int(screenSize.width),
            height: Int(screenSize.height),
            activeApp: appName,
            activeWindow: ""
        )
    }
}
