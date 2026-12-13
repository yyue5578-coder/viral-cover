// 用法: swift handclose.swift 抠图.png 输出.png 半径 x,y,w,h [x,y,w,h ...]
// 在手的范围内做形态学闭运算（先膨胀再腐蚀），把指缝填平，输出「人物 + 填平的手」的白色剪影，用来描整只手的白边。
import Foundation
import CoreImage
import ImageIO
import UniformTypeIdentifiers

let a = CommandLine.arguments
guard a.count >= 5, let src = CIImage(contentsOf: URL(fileURLWithPath: a[1])), let R = Double(a[3]) else {
    FileHandle.standardError.write("用法: swift handclose.swift 抠图.png 输出.png 半径 x,y,w,h ...\n".data(using: .utf8)!); exit(1)
}
let ext = src.extent, H = ext.height
// 用「高斯模糊 + 阈值」做膨胀和腐蚀：各方向对称、不会偏位（系统自带的 CIMorphology 大半径时形状会歪）
func alphaOnly(_ img: CIImage) -> CIImage {
    let f = CIFilter(name: "CIColorMatrix")!; f.setValue(img, forKey: kCIInputImageKey)
    for k in ["inputRVector", "inputGVector", "inputBVector"] { f.setValue(CIVector(x: 0, y: 0, z: 0, w: 0), forKey: k) }
    f.setValue(CIVector(x: 0, y: 0, z: 0, w: 1), forKey: "inputAVector")
    f.setValue(CIVector(x: 0, y: 0, z: 0, w: 0), forKey: "inputBiasVector")
    return f.outputImage!
}
func blurThreshold(_ img: CIImage, sigma: Double, at t: Double) -> CIImage {
    let b = img.clampedToExtent().applyingGaussianBlur(sigma: sigma).cropped(to: img.extent)
    // alpha' = (alpha - t) * 25 + 0.5，再夹到 0–1：阈值附近留一点过渡，边缘不锯齿
    let f = CIFilter(name: "CIColorMatrix")!; f.setValue(b, forKey: kCIInputImageKey)
    for k in ["inputRVector", "inputGVector", "inputBVector"] { f.setValue(CIVector(x: 0, y: 0, z: 0, w: 0), forKey: k) }
    f.setValue(CIVector(x: 0, y: 0, z: 0, w: 25), forKey: "inputAVector")
    f.setValue(CIVector(x: 0, y: 0, z: 0, w: CGFloat(0.5 - 25 * t)), forKey: "inputBiasVector")
    let c = CIFilter(name: "CIColorClamp")!; c.setValue(f.outputImage!, forKey: kCIInputImageKey)
    return c.outputImage!.cropped(to: img.extent)
}
let pad = CGFloat(R * 3 + 4)
let canvas = ext.insetBy(dx: -pad, dy: -pad)
let a0 = alphaOnly(src).composited(over: CIImage(color: .clear).cropped(to: canvas)).cropped(to: canvas)
let sigma = R / 2
let dil = blurThreshold(a0, sigma: sigma, at: 0.08)      // 膨胀
let closed = blurThreshold(dil, sigma: sigma, at: 0.92)  // 腐蚀回来 = 闭运算
var union = src
for s in a[4...] {
    let v = s.split(separator: ",").compactMap { Double($0) }
    guard v.count == 4 else { continue }
    // 输入坐标以左上为原点，CoreImage 以左下为原点
    let rect = CGRect(x: v[0], y: Double(H) - v[1] - v[3], width: v[2], height: v[3])
    union = closed.cropped(to: rect).composited(over: union)
}
union = union.cropped(to: ext)
let white = CIImage(color: .white).cropped(to: ext)
let f = CIFilter(name: "CISourceInCompositing")!
f.setValue(white, forKey: kCIInputImageKey); f.setValue(union, forKey: kCIInputBackgroundImageKey)
let out = f.outputImage!.cropped(to: ext)
let ctx = CIContext()
let cs = CGColorSpace(name: CGColorSpace.sRGB)!
try! ctx.writePNGRepresentation(of: out, to: URL(fileURLWithPath: a[2]), format: .RGBA8, colorSpace: cs)
