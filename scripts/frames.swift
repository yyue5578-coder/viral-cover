// 从视频抽帧。
//   swift frames.swift <视频> <输出目录> count=60 [maxw=540]      均匀抽 N 帧（默认缩小成 jpg，用来挑）
//   swift frames.swift <视频> <输出目录> times=12.3,12.5 [maxw=0]  按时间点抽原尺寸 png
import AVFoundation
import AppKit
let a = CommandLine.arguments
guard a.count >= 4 else { print("用法见文件头"); exit(2) }
let url = URL(fileURLWithPath: a[1]); let outDir = a[2]
var opts: [String: String] = [:]
for s in a.dropFirst(3) { let kv = s.split(separator: "=", maxSplits: 1).map(String.init); if kv.count == 2 { opts[kv[0]] = kv[1] } }
try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
let asset = AVURLAsset(url: url)
let dur = asset.duration.seconds
guard dur.isFinite, dur > 0 else { print("读不到视频时长"); exit(1) }
var times: [Double] = []
if let t = opts["times"] { times = t.split(separator: ",").compactMap { Double($0) } }
else { let n = Int(opts["count"] ?? "60")!; times = (0..<n).map { (Double($0) + 0.5) * dur / Double(n) } }
let defaultW = opts["times"] != nil ? "0" : "540"
let maxW = Double(opts["maxw"] ?? defaultW)!
let gen = AVAssetImageGenerator(asset: asset)
gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = .zero; gen.requestedTimeToleranceAfter = .zero
if maxW > 0 { gen.maximumSize = CGSize(width: maxW, height: maxW * 4) }
let small = maxW > 0
for t in times where t >= 0 && t <= dur {
  do {
    let cg = try gen.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil)
    let rep = NSBitmapImageRep(cgImage: cg)
    let data = small ? rep.representation(using: .jpeg, properties: [.compressionFactor: 0.85])!
                     : rep.representation(using: .png, properties: [:])!
    let p = String(format: "%@/f_%07.2f.%@", outDir, t, small ? "jpg" : "png")
    try data.write(to: URL(fileURLWithPath: p))
  } catch { print("抽帧失败", t, error) }
}
print(String(format: "duration=%.2f frames=%d", dur, times.count))
