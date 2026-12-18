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

        guard let cgImage = CGDisplayCreateImage(CGMainDisplayID()) else {
            return nil
        }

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
        guard let dest = CGImageDestinationCreateWithData(
            data,
            UTType.jpeg.identifier as CFString,
            1,
            nil
        ) else {
            return nil
        }
        let props = [kCGImageDestinationLossyCompressionQuality: quality] as CFDictionary
        CGImageDestinationAddImage(dest, targetImage, props)
        guard CGImageDestinationFinalize(dest) else {
            return nil
        }

        return CapturedScreen(
            imageBase64: (data as Data).base64EncodedString(),
            width: Int(screenSize.width),
            height: Int(screenSize.height),
            activeApp: appName,
            activeWindow: ""
        )
    }
}
