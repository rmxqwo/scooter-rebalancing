// Print docs/deck/deck.html (1280x720 slides) to a vector PDF with WebKit. macOS only.
// Other page sizes: add width and height. Usage: swift scripts/html_to_pdf.swift docs/deck/deck.html results/presentation.pdf
import Cocoa
import PDFKit
import WebKit

let html = URL(fileURLWithPath: CommandLine.arguments[1])
let out = URL(fileURLWithPath: CommandLine.arguments[2])
let W = CommandLine.arguments.count > 4 ? Double(CommandLine.arguments[3])! : 1280
let H = CommandLine.arguments.count > 4 ? Double(CommandLine.arguments[4])! : 720
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let view = WKWebView(frame: NSRect(x: 0, y: 0, width: W, height: H))
let window = NSWindow(contentRect: view.frame, styleMask: [.borderless], backing: .buffered, defer: false)
window.contentView = view
view.loadFileURL(html, allowingReadAccessTo: html.deletingLastPathComponent())
let deck = PDFDocument()

func page(_ i: Int, _ total: Int) {
    if i == total {
        deck.write(to: out)
        print("wrote \(out.path) (\(total) pages)")
        exit(0)
    }
    let cfg = WKPDFConfiguration()
    cfg.rect = NSRect(x: 0, y: H * Double(i), width: W, height: H)
    view.createPDF(configuration: cfg) { result in
        switch result {
        case .success(let data):
            if let p = PDFDocument(data: data)?.page(at: 0) { deck.insert(p, at: deck.pageCount) }
            page(i + 1, total)
        case .failure(let error):
            print("PDF failed: \(error)")
            exit(1)
        }
    }
}

DispatchQueue.main.asyncAfter(deadline: .now() + 2.5) {
    view.evaluateJavaScript("document.querySelectorAll('section').length") { value, _ in
        page(0, value as? Int ?? 0)
    }
}
app.run()
