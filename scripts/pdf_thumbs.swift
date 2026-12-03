// Render every PDF page as a small JPEG: swift pdf_thumbs.swift file.pdf outdir
import AppKit
import PDFKit
let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
for i in 0..<doc.pageCount {
    let image = doc.page(at: i)!.thumbnail(of: NSSize(width: 900, height: 506), for: .mediaBox)
    let rep = NSBitmapImageRep(data: image.tiffRepresentation!)!
    try! rep.representation(using: .jpeg, properties: [.compressionFactor: 0.85])!
        .write(to: URL(fileURLWithPath: CommandLine.arguments[2] + "/\(i + 1).jpg"))
}
