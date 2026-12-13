// 抠人物 + 测量：输出透明底抠图 PNG（与原图同尺寸），并打印 JSON：
//   w,h 原图尺寸；headTop 头顶（头发最高点）y；person [x0,y0,x1,y1] 人物范围；
//   face [x,y,w,h] 最大的人脸（五官关键点范围 + 额头，左上角坐标系，像素）；faceBox Vision 原始人脸框；grid 人物占位粗网格（排版脚本用来算字被挡住多少）
//   swift analyze.swift 底图.png 抠图.png [预览.jpg] > 底图.json
//   给了第三个参数时，另存一张「抠图叠在品红底上」的预览，方便检查有没有多抠、少抠
import Vision
import AppKit
import CoreImage
let a = CommandLine.arguments
guard a.count >= 3, let ci = CIImage(contentsOf: URL(fileURLWithPath: a[1])) else { print("读不到图片"); exit(2) }
let handler = VNImageRequestHandler(ciImage: ci)
let maskReq = VNGenerateForegroundInstanceMaskRequest()
let faceReq = VNDetectFaceLandmarksRequest()
try handler.perform([maskReq, faceReq])
guard let obs = maskReq.results?.first else { print("没识别到人物"); exit(1) }
let masked = try obs.generateMaskedImage(ofInstances: obs.allInstances, from: handler, croppedToInstancesExtent: false)
let ctx = CIContext()
let srgb = CGColorSpace(name: CGColorSpace.sRGB)!
let mci = CIImage(cvPixelBuffer: masked)
try ctx.writePNGRepresentation(of: mci, to: URL(fileURLWithPath: a[2]), format: .RGBA8, colorSpace: srgb)
if a.count >= 4 {
  let bg = CIImage(color: CIColor(red: 1, green: 0, blue: 1)).cropped(to: mci.extent)
  let prev = mci.composited(over: bg)
  try ctx.writeJPEGRepresentation(of: prev, to: URL(fileURLWithPath: a[3]), colorSpace: srgb, options: [:])
}
let cg = ctx.createCGImage(mci, from: mci.extent, format: .RGBA8, colorSpace: srgb)!
let W = cg.width, H = cg.height
var buf = [UInt8](repeating: 0, count: W * H * 4)
let bctx = CGContext(data: &buf, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W * 4, space: srgb,
                     bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
bctx.draw(cg, in: CGRect(x: 0, y: 0, width: W, height: H))
func alpha(_ x: Int, _ y: Int) -> UInt8 { buf[(y * W + x) * 4 + 3] }
var headTop = -1, y1 = 0, x0 = W, x1 = 0
let minRow = max(3, W / 400)
for y in 0..<H {
  var cnt = 0
  for x in 0..<W where alpha(x, y) > 128 { cnt += 1; if x < x0 { x0 = x }; if x > x1 { x1 = x } }
  if cnt >= minRow { if headTop < 0 { headTop = y }; y1 = y }
}
let cell = Int((Double(max(W, H)) / 240).rounded(.up))
var rows: [String] = []
var gy = 0
while gy < H {
  var r = ""; var gx = 0
  while gx < W { r += alpha(min(gx + cell / 2, W - 1), min(gy + cell / 2, H - 1)) > 128 ? "1" : "0"; gx += cell }
  rows.append(r); gy += cell
}
var res: [String: Any] = ["w": W, "h": H, "headTop": headTop, "person": [x0, headTop, x1, y1],
                          "instances": obs.allInstances.count, "grid": ["cell": cell, "rows": rows]]
if let f = (faceReq.results ?? []).max(by: { $0.boundingBox.width * $0.boundingBox.height < $1.boundingBox.width * $1.boundingBox.height }) {
  let b = f.boundingBox, w = Double(W), h = Double(H)
  res["faceBox"] = [b.minX * w, (1 - b.maxY) * h, b.width * w, b.height * h].map { $0.rounded() }
  // 用五官关键点（眉毛到下巴）算贴合的脸部范围，再往上补额头
  if let pts = f.landmarks?.allPoints?.normalizedPoints, !pts.isEmpty {
    let xs = pts.map { (Double(b.minX) + Double($0.x) * Double(b.width)) * w }
    let ys = pts.map { h - (Double(b.minY) + Double($0.y) * Double(b.height)) * h }
    let fx0 = xs.min()!, fx1 = xs.max()!, fy0 = ys.min()!, fy1 = ys.max()!
    let fh = fy1 - fy0, padX = (fx1 - fx0) * 0.04
    res["face"] = [fx0 - padX, fy0 - fh * 0.35, fx1 - fx0 + 2 * padX, fh * 1.35].map { $0.rounded() }
  } else { res["face"] = res["faceBox"] }
}
print(String(data: try JSONSerialization.data(withJSONObject: res, options: [.sortedKeys]), encoding: .utf8)!)
