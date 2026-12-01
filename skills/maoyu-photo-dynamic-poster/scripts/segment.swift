// Subject / person mask with Apple Vision (offline, macOS 14+).
// usage: segment <input-image> <output-mask.png> [foreground|person]
// Prints "OK <w>x<h>" or "NO_SUBJECT". Mask is white = subject, same orientation as the
// EXIF-corrected input image.
import Foundation
import Vision
import CoreImage

let args = CommandLine.arguments
guard args.count >= 3 else {
    FileHandle.standardError.write("usage: segment <in> <out.png> [foreground|person]\n".data(using: .utf8)!)
    exit(2)
}
let input = URL(fileURLWithPath: args[1])
let output = URL(fileURLWithPath: args[2])
let mode = args.count > 3 ? args[3] : "foreground"

guard let image = CIImage(contentsOf: input, options: [.applyOrientationProperty: true]) else {
    FileHandle.standardError.write("cannot read image\n".data(using: .utf8)!)
    exit(2)
}
let handler = VNImageRequestHandler(ciImage: image, options: [:])
var mask: CIImage? = nil

do {
    if mode == "person" {
        let req = VNGeneratePersonSegmentationRequest()
        req.qualityLevel = .accurate
        req.outputPixelFormat = kCVPixelFormatType_OneComponent8
        try handler.perform([req])
        if let buf = req.results?.first?.pixelBuffer {
            var m = CIImage(cvPixelBuffer: buf)
            let sx = image.extent.width / m.extent.width
            let sy = image.extent.height / m.extent.height
            m = m.transformed(by: CGAffineTransform(scaleX: sx, y: sy))
            mask = m
        }
    } else {
        let req = VNGenerateForegroundInstanceMaskRequest()
        try handler.perform([req])
        if let obs = req.results?.first, !obs.allInstances.isEmpty {
            let buf = try obs.generateScaledMaskForImage(forInstances: obs.allInstances, from: handler)
            mask = CIImage(cvPixelBuffer: buf)
        }
    }
} catch {
    FileHandle.standardError.write("vision error: \(error)\n".data(using: .utf8)!)
    exit(4)
}

guard let m = mask else { print("NO_SUBJECT"); exit(3) }
let ctx = CIContext()
let gray = CGColorSpaceCreateDeviceGray()
do {
    try ctx.writePNGRepresentation(of: m.cropped(to: image.extent), to: output, format: .L8, colorSpace: gray)
} catch {
    FileHandle.standardError.write("write error: \(error)\n".data(using: .utf8)!)
    exit(5)
}
print("OK \(Int(image.extent.width))x\(Int(image.extent.height))")
