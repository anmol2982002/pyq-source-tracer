import Foundation
import Vision
import ImageIO

struct WordBox: Codable {
    let text: String
    let x0: Double
    let y0: Double
    let x1: Double
    let y1: Double
}

struct LineBox: Codable {
    let text: String
    let confidence: Float
    let x0: Double
    let y0: Double
    let x1: Double
    let y1: Double
    let words: [WordBox]
}

struct OcrResult: Codable {
    let path: String
    let ok: Bool
    let error: String?
    let lines: [LineBox]
}

func convertRect(_ r: CGRect) -> (Double, Double, Double, Double) {
    let x0 = max(0.0, min(1.0, Double(r.origin.x)))
    let x1 = max(0.0, min(1.0, Double(r.origin.x + r.size.width)))
    let y0 = max(0.0, min(1.0, 1.0 - Double(r.origin.y + r.size.height)))
    let y1 = max(0.0, min(1.0, 1.0 - Double(r.origin.y)))
    return (x0, y0, x1, y1)
}

func extractWords(from candidate: VNRecognizedText) -> [WordBox] {
    let str = candidate.string
    var words: [WordBox] = []
    var currentStart: String.Index? = nil

    for idx in str.indices {
        let ch = str[idx]
        if ch.isWhitespace {
            if let start = currentStart {
                let range = start..<idx
                let token = String(str[range])
                if let rect = try? candidate.boundingBox(for: range)?.boundingBox {
                    let (x0, y0, x1, y1) = convertRect(rect)
                    words.append(WordBox(text: token, x0: x0, y0: y0, x1: x1, y1: y1))
                }
                currentStart = nil
            }
        } else if currentStart == nil {
            currentStart = idx
        }
    }
    if let start = currentStart {
        let range = start..<str.endIndex
        let token = String(str[range])
        if let rect = try? candidate.boundingBox(for: range)?.boundingBox {
            let (x0, y0, x1, y1) = convertRect(rect)
            words.append(WordBox(text: token, x0: x0, y0: y0, x1: x1, y1: y1))
        }
    }
    return words
}

func recognizeImage(at path: String) -> OcrResult {
    let url = URL(fileURLWithPath: path)
    guard FileManager.default.fileExists(atPath: path) else {
        return OcrResult(path: path, ok: false, error: "File not found", lines: [])
    }

    var capturedLines: [LineBox] = []
    var requestError: Error?

    let request = VNRecognizeTextRequest { req, err in
        if let err = err {
            requestError = err
            return
        }
        guard let observations = req.results as? [VNRecognizedTextObservation] else { return }
        for obs in observations {
            guard let top = obs.topCandidates(1).first else { continue }
            let (x0, y0, x1, y1) = convertRect(obs.boundingBox)
            let words = extractWords(from: top)
            capturedLines.append(LineBox(
                text: top.string,
                confidence: top.confidence,
                x0: x0, y0: y0, x1: x1, y1: y1,
                words: words
            ))
        }
    }
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    request.recognitionLanguages = ["en-US"]

    let handler = VNImageRequestHandler(url: url, options: [:])
    do {
        try handler.perform([request])
        if let err = requestError {
            return OcrResult(path: path, ok: false, error: err.localizedDescription, lines: [])
        }
        return OcrResult(path: path, ok: true, error: nil, lines: capturedLines)
    } catch {
        return OcrResult(path: path, ok: false, error: error.localizedDescription, lines: [])
    }
}

let encoder = JSONEncoder()
let args = Array(CommandLine.arguments.dropFirst())

if args == ["--stdin"] {
    while let line = readLine() {
        let trimmed = line.trimmingCharacters(in: .whitespacesAndNewlines)
        if trimmed.isEmpty { continue }
        let res = recognizeImage(at: trimmed)
        if let data = try? encoder.encode(res), let str = String(data: data, encoding: .utf8) {
            print(str)
            fflush(stdout)
        }
    }
} else {
    var results: [OcrResult] = []
    for path in args {
        results.append(recognizeImage(at: path))
    }
    if let data = try? encoder.encode(results), let str = String(data: data, encoding: .utf8) {
        print(str)
    }
}
