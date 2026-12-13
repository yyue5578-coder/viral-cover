// 给候选帧打分：Vision 人脸拍摄质量（综合清晰度、表情、光线、闭眼等），按分数从高到低输出 JSON。
//   swift rank.swift 帧1.jpg 帧2.jpg ... > rank.json
import Vision
import AppKit
var out: [[String: Any]] = []
for p in CommandLine.arguments.dropFirst() {
  guard let img = NSImage(contentsOfFile: p), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
  let w = Double(cg.width), h = Double(cg.height)
  let req = VNDetectFaceCaptureQualityRequest()
  try? VNImageRequestHandler(cgImage: cg).perform([req])
  let faces = req.results ?? []
  var d: [String: Any] = ["file": p, "faces": faces.count, "quality": 0.0]
  if let f = faces.max(by: { $0.boundingBox.width * $0.boundingBox.height < $1.boundingBox.width * $1.boundingBox.height }) {
    let b = f.boundingBox
    d["quality"] = (Double(f.faceCaptureQuality ?? 0) * 1000).rounded() / 1000
    d["face"] = [b.minX * w, (1 - b.maxY) * h, b.width * w, b.height * h].map { $0.rounded() }
  }
  out.append(d)
}
out.sort { ($0["quality"] as! Double) > ($1["quality"] as! Double) }
print(String(data: try JSONSerialization.data(withJSONObject: out, options: [.prettyPrinted, .sortedKeys]), encoding: .utf8)!)
