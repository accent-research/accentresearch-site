// Generates the Accent Research, LLC SVG logos:
//   1. AR monogram (`public/logo-monogram.svg`): Aldrich's A on the first row and Aldrich's R
//      (its stem, bowl and middle bar) on the second, woven together. The A's right leg runs on
//      down: behind the R's top half, showing through the R's counter as three bars, then in
//      front, solid, as the R's lower-right leg, joined to the bottom of the R's ring.
//   2. Full lockup (`public/logo.svg`): the monogram with "CCENT" and "ESEARCH LLC" in Saira
//      (semi-expanded, semibold) at a third of the letters' height, centred on each letter.
// Both fonts are under the SIL Open Font License 1.1 (`design/fonts/`); every glyph is converted
// to vector outlines, so the SVGs have no runtime font dependency.
//
// Writes, into public/ (or the folder given):
//   logo.svg, logo-monogram.svg            burnt orange, for light backgrounds
//   logo-dark.svg, logo-monogram-dark.svg  amber, for the site's dark mode
//   favicon.svg, favicon.ico, apple-touch-icon.png
//                                          the monogram, amber on a near-black tile (shows on
//                                          light and dark tab bars alike)
//
// Usage (from the repository root):
//   swift design/make-logo-svg.swift [output folder]

import CoreGraphics
import CoreText
import Foundation
import ImageIO

let args = CommandLine.arguments
let outDir = args.count > 1 ? args[1] : "public"
let ink = "#9A3D00"             // the logo on light backgrounds (the site's light accent)
let inkDark = "#F08724"         // on dark backgrounds (the site's dark accent, amber)
let tileColor = "#060405"       // the favicon's tile (the site's dark background)
let tileInk = "#F08724"         // the favicon's letters

func loadFont(_ path: String, _ axes: [String: CGFloat] = [:]) -> CTFont {
    guard let descs = CTFontManagerCreateFontDescriptorsFromURL(URL(fileURLWithPath: path) as CFURL)
        as? [CTFontDescriptor], var desc = descs.first
    else {
        fputs("error: cannot load font at \(path)\n", stderr)
        exit(1)
    }
    if !axes.isEmpty {
        var variation: [NSNumber: NSNumber] = [:]
        for (tag, value) in axes {
            let code = tag.unicodeScalars.reduce(UInt32(0)) { $0 << 8 | $1.value }
            variation[NSNumber(value: code)] = NSNumber(value: Double(value))
        }
        desc = CTFontDescriptorCreateCopyWithAttributes(desc, [kCTFontVariationAttribute: variation] as CFDictionary)
    }
    return CTFontCreateWithFontDescriptor(desc, 1000, nil)
}

let aldrich = loadFont("design/fonts/Aldrich/Aldrich-Regular.ttf")
let saira = loadFont("design/fonts/Saira/Saira-Variable.ttf", ["wdth": 112.5, "wght": 650])

// Output space: the letters' cap height H, y grows downward; the A's row at 0...H.
let H: CGFloat = 700.0
let rTopY: CGFloat = 758.0          // the R's row starts here before `drop`
let addStem: CGFloat = 68.0         // emboldening: added to vertical stems (Aldrich's are 100)
let addBar: CGFloat = 34.0          // emboldening: added to horizontal bars (Aldrich's are 100)

// The weave, in Aldrich's font units (cap height 700).
let drop: CGFloat = 90              // the R sits this much lower, so the A's leg shows on its way in
let gapTop: CGFloat = 32            // the gap around the R's top half, in front of the leg
let bars = 3                        // the leg in the counter: bars, with one more space than bars
// The words: a third of the letters' height, centred on each; tracking as a share of that.
let wordSize: CGFloat = 1.0 / 3.0
let wordTracking: CGFloat = 0.06

let rawCap = CTFontGetCapHeight(aldrich)
let scale = H / (rawCap + addBar)

func glyphPath(_ font: CTFont, _ ch: Character) -> (path: CGPath, advance: CGFloat) {
    var chars = Array(String(ch).utf16)
    var glyph = CGGlyph(0)
    CTFontGetGlyphsForCharacters(font, &chars, &glyph, 1)
    var adv = CGSize.zero
    CTFontGetAdvancesForGlyphs(font, .horizontal, &glyph, &adv, 1)
    return (CTFontCreatePathForGlyph(font, glyph, nil) ?? CGMutablePath(), adv.width)
}

func polygon(_ pts: [CGPoint]) -> CGPath {
    let p = CGMutablePath()
    p.addLines(between: pts)
    p.closeSubpath()
    return p
}

func rect(_ x0: CGFloat, _ y0: CGFloat, _ x1: CGFloat, _ y1: CGFloat) -> CGPath {
    polygon([CGPoint(x: x0, y: y0), CGPoint(x: x1, y: y0), CGPoint(x: x1, y: y1), CGPoint(x: x0, y: y1)])
}

func translated(_ path: CGPath, _ dx: CGFloat, _ dy: CGFloat) -> CGPath {
    var t = CGAffineTransform(translationX: dx, y: dy)
    return path.copy(using: &t)!
}

// Grows a font-space path by addStem horizontally and addBar vertically (in total).
func embolden(_ path: CGPath) -> CGPath {
    let ratioX = addBar / addStem
    var squash = CGAffineTransform(scaleX: ratioX, y: 1.0)
    let compressed = path.copy(using: &squash)!
    let stroke = compressed.copy(strokingWithWidth: addBar, lineCap: .butt, lineJoin: .miter, miterLimit: 6)
    var stretch = CGAffineTransform(scaleX: 1.0 / ratioX, y: 1.0)
    return compressed.union(stroke, using: .winding).copy(using: &stretch)!
}

// A path grown by `g` all round.
func grownBy(_ p: CGPath, _ g: CGFloat) -> CGPath {
    p.union(p.copy(strokingWithWidth: 2 * g, lineCap: .round, lineJoin: .round, miterLimit: 4), using: .winding)
}

// Places an emboldened font-space path (y up) with its origin at x and its baseline at `baseline`.
func place(_ path: CGPath, x: CGFloat, baseline: CGFloat, scale s: CGFloat) -> CGPath {
    var t = CGAffineTransform(translationX: x, y: baseline - addBar * 0.5 * s).scaledBy(x: s, y: -s)
    return path.copy(using: &t)!
}

// The monogram in emboldened font units (y up): the A's baseline at 0, the R's at `bottom`.
let bottom = -(rTopY / scale) - drop
let aGlyph = glyphPath(aldrich, "A").path
let rGlyph = glyphPath(aldrich, "R").path
// Aldrich's A: its right leg's outer edge, the leg's horizontal width, the R's bar heights.
let footR: CGFloat = 669.921875, legW: CGFloat = 100.09765625
let legSlope: CGFloat = (669.921875 - 399.90234375) / 700.1953125
func legOuter(_ y: CGFloat) -> CGFloat { footR - legSlope * y }
let waist: CGFloat = 283.203125, waistTop: CGFloat = 379.8828125, topBar: CGFloat = 600.09765625

func buildMonogram() -> (path: CGPath, aRight: CGFloat, rRight: CGFloat) {
    // The R without its own leg (its stem, bowl and middle bar), placed so the A's line leaves
    // its middle bar where Aldrich's own R leg does.
    let xR = legOuter(bottom + waist) - 518.06640625
    let upper = rGlyph.intersection(rect(-100, waist, 1000, 800), using: .winding)
    let stem = rGlyph.intersection(rect(-100, -50, 189.94140625, waist + 1), using: .winding)
    let rGrown = embolden(translated(upper.union(stem, using: .winding), xR, bottom))
    // The A and its right leg running on down to the R's baseline.
    let leg = polygon([
        CGPoint(x: legOuter(10) - legW, y: 10), CGPoint(x: legOuter(10), y: 10),
        CGPoint(x: legOuter(bottom), y: bottom), CGPoint(x: legOuter(bottom) - legW, y: bottom),
    ])
    let line = embolden(aGlyph.union(leg, using: .winding))
    // Above the middle of the counter the R is in front; from there down the leg is, solid,
    // and the bottom of the R's ring joins it like an R's own leg.
    let split = bottom + (waistTop + topBar) / 2
    let rTop = rGrown.intersection(rect(-2000, split, 4000, 2000), using: .winding)
    let rBack = rGrown.intersection(rect(-2000, -4000, 4000, split), using: .winding)
    let lineFront = line.intersection(rect(-2000, -4000, 4000, split), using: .winding)
    let lineCut = line.subtracting(grownBy(rTop, gapTop), using: .winding).union(lineFront, using: .winding)
    var mono = rBack.union(lineCut, using: .winding).union(rTop, using: .winding)

    // In the counter the leg shows as `bars` bars with a space above, between and below, all
    // the same height and filling the counter's height. A bar that would come within that
    // space of the ring ends at exactly that distance, following the ring's inner contour;
    // the others end at the leg's own edge.
    let counter = rect(xR + 189.94140625 + addStem / 2, bottom + waistTop + addBar / 2,
                       xR + 542.96875 - addStem / 2, bottom + topBar - addBar / 2)
    let inside = line.intersection(counter, using: .winding)
    let low = bottom + waistTop + addBar / 2
    let space = (topBar - addBar - waistTop) / CGFloat(2 * bars + 1)
    let clear = grownBy(rGrown, space)
    let leftX0 = legOuter(bottom) - legW - addStem / 2, leftX1 = legOuter(800) - legW - addStem / 2
    let rightOfLegLeft = polygon([
        CGPoint(x: leftX0, y: bottom), CGPoint(x: 4000, y: bottom), CGPoint(x: 4000, y: 800), CGPoint(x: leftX1, y: 800),
    ])
    let open = counter.subtracting(rGrown, using: .winding).intersection(rightOfLegLeft, using: .winding)
    let shown = CGMutablePath()
    for i in 0 ..< bars {
        let band = rect(-2000, low + space * CGFloat(2 * i + 1), 4000, low + space * CGFloat(2 * i + 2))
        let inLeg = inside.intersection(band, using: .winding)
        let reaches = !inLeg.intersection(clear, using: .winding).boundingBoxOfPath.isEmpty
        shown.addPath(reaches
            ? open.intersection(band, using: .winding).subtracting(clear, using: .winding)
            : inLeg)
    }
    // Only the leg comes out of the counter, never the ring (a hair wider, so no sliver of
    // its edge is left between the bars).
    let legInCounter = grownBy(line, 1).intersection(counter, using: .winding).subtracting(rGrown, using: .winding)
    mono = mono.subtracting(legInCounter, using: .winding).union(shown, using: .winding)
    return (mono, footR + addStem / 2, max(xR + 643.06640625, legOuter(bottom)) + addStem / 2)
}

// A word in Saira, its cap height `cap`, its left edge at x, on `baseline` (output space).
func word(_ text: String, x: CGFloat, baseline: CGFloat, cap: CGFloat) -> (path: CGPath, maxX: CGFloat) {
    let s = cap / CTFontGetCapHeight(saira)
    var combined: CGPath = CGMutablePath()
    var cursor = x
    for (i, ch) in text.enumerated() {
        let (path, advance) = glyphPath(saira, ch)
        if i == 0 { cursor -= path.boundingBoxOfPath.minX * s }
        var t = CGAffineTransform(translationX: cursor, y: baseline).scaledBy(x: s, y: -s)
        combined = combined.union(path.copy(using: &t)!, using: .winding)
        cursor += advance * s + wordTracking * cap
    }
    return (combined, combined.boundingBoxOfPath.maxX)
}

// Compact SVG path data: relative commands, coordinates to 0.1 (a tenth of a pixel at the
// SVGs' size), H and V for straight runs, and no separator where a minus sign or a decimal
// point already separates two numbers.
func svgPathData(_ path: CGPath) -> String {
    var out = ""
    var last: Character = " "
    func num(_ v: CGFloat) -> String {
        var t = String(format: "%.1f", (v * 10).rounded() / 10)
        if t.hasSuffix(".0") { t.removeLast(2) }
        if t == "-0" { t = "0" }
        if t.hasPrefix("0.") { t.removeFirst() } else if t.hasPrefix("-0.") { t = "-" + t.dropFirst(2) }
        return t
    }
    var lastHadDot = false
    func emit(_ command: Character, _ values: [CGFloat]) {
        var needsLetter = command != last || command == "m" || command == "z"
        for v in values {
            let t = num(v)
            if needsLetter {
                out.append(command)
                needsLetter = false
            } else if !(t.hasPrefix("-") || (t.hasPrefix(".") && lastHadDot)) {
                out.append(" ")
            }
            out.append(t)
            lastHadDot = t.contains(".")
        }
        if needsLetter { out.append(command) }
        // After a move, more pairs would be lines: a following "l" needs no letter of its own.
        last = command == "m" ? "l" : command
    }
    var current = CGPoint.zero, start = CGPoint.zero
    func rel(_ p: CGPoint) -> (CGFloat, CGFloat) {
        (((p.x - current.x) * 10).rounded() / 10, ((p.y - current.y) * 10).rounded() / 10)
    }
    func advance(_ p: CGPoint) {
        // Track the rounded position, so rounding errors don't add up along the path.
        let (dx, dy) = rel(p)
        current = CGPoint(x: current.x + dx, y: current.y + dy)
    }
    path.applyWithBlock { el in
        let p = el.pointee.points
        switch el.pointee.type {
        case .moveToPoint:
            let (dx, dy) = rel(p[0])
            emit("m", [dx, dy]); advance(p[0]); start = current
        case .addLineToPoint:
            let (dx, dy) = rel(p[0])
            if dx == 0, dy == 0 { break }
            if dy == 0 { emit("h", [dx]) } else if dx == 0 { emit("v", [dy]) } else { emit("l", [dx, dy]) }
            advance(p[0])
        case .addQuadCurveToPoint:
            let (cx, cy) = rel(p[0]), (dx, dy) = rel(p[1])
            emit("q", [cx, cy, dx, dy]); advance(p[1])
        case .addCurveToPoint:
            let (c1x, c1y) = rel(p[0]), (c2x, c2y) = rel(p[1]), (dx, dy) = rel(p[2])
            emit("c", [c1x, c1y, c2x, c2y, dx, dy]); advance(p[2])
        case .closeSubpath:
            emit("z", []); current = start
        @unknown default: break
        }
    }
    return out
}

func writeFile(_ text: String, _ name: String) {
    let url = URL(fileURLWithPath: outDir).appending(path: name)
    try! FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
    try! text.write(to: url, atomically: false, encoding: .utf8)
}

// `path` scaled to `height` (less `pad` above and below), centred in its own width.
func fitted(_ path: CGPath, height: CGFloat, pad: CGFloat) -> (path: CGPath, width: CGFloat) {
    let bounds = path.boundingBoxOfPath
    let s = (height - 2 * pad) / bounds.height
    let width = ceil(bounds.width * s + 2 * pad)
    var tr = CGAffineTransform(translationX: (width - bounds.width * s) / 2 - bounds.minX * s, y: pad - bounds.minY * s)
        .scaledBy(x: s, y: s)
    return (path.copy(using: &tr)!, width)
}

func writeSVG(_ path: CGPath, _ name: String, title: String, fill: String) {
    let (shape, width) = fitted(path, height: 512, pad: 16)
    let w = Int(width)
    writeFile("""
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 \(w) 512" width="\(w)" height="512" role="img" aria-label="\(title)">\
    <title>\(title)</title><!-- \(comment) --><path fill="\(fill)" d="\(svgPathData(shape))"/></svg>

    """, name)
    print("wrote \(name) (\(w)x512)")
}

// The monogram, tileInk on a tileColor rounded tile, in a square of `size` (the tile's corners
// `radius`, 0 for a full square), with `inset` around the letters.
func tile(_ monogram: CGPath, size: CGFloat, radius: CGFloat, inset: CGFloat) -> (tile: CGPath, letters: CGPath) {
    let (shape, width) = fitted(monogram, height: size - 2 * inset, pad: 0)
    let letters = translated(shape, (size - width) / 2, inset)
    let square = CGPath(roundedRect: CGRect(x: 0, y: 0, width: size, height: size),
                        cornerWidth: radius, cornerHeight: radius, transform: nil)
    return (square, letters)
}

func png(_ monogram: CGPath, pixels: Int, radius: CGFloat) -> Data {
    let size = CGFloat(pixels)
    let (square, letters) = tile(monogram, size: size, radius: radius * size, inset: size * 0.12)
    let ctx = CGContext(data: nil, width: pixels, height: pixels, bitsPerComponent: 8, bytesPerRow: 0,
                        space: CGColorSpace(name: CGColorSpace.sRGB)!,
                        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    ctx.translateBy(x: 0, y: size)
    ctx.scaleBy(x: 1, y: -1)
    func color(_ hex: String) -> CGColor {
        let v = Int(hex.dropFirst(), radix: 16)!
        return CGColor(srgbRed: CGFloat(v >> 16 & 255) / 255, green: CGFloat(v >> 8 & 255) / 255,
                       blue: CGFloat(v & 255) / 255, alpha: 1)
    }
    ctx.addPath(square); ctx.setFillColor(color(tileColor)); ctx.fillPath()
    ctx.addPath(letters); ctx.setFillColor(color(tileInk)); ctx.fillPath()
    let data = NSMutableData()
    let dest = CGImageDestinationCreateWithData(data, "public.png" as CFString, 1, nil)!
    CGImageDestinationAddImage(dest, ctx.makeImage()!, nil)
    CGImageDestinationFinalize(dest)
    return data as Data
}

// An .ico holding PNG images (every current browser reads these).
func ico(_ images: [(pixels: Int, png: Data)]) -> Data {
    var data = Data([0, 0, 1, 0, UInt8(images.count), 0])
    var offset = 6 + 16 * images.count
    for image in images {
        let side = UInt8(image.pixels >= 256 ? 0 : image.pixels)
        data += [side, side, 0, 0, 1, 0, 32, 0]
        withUnsafeBytes(of: UInt32(image.png.count).littleEndian) { data += $0 }
        withUnsafeBytes(of: UInt32(offset).littleEndian) { data += $0 }
        offset += image.png.count
    }
    for image in images { data += image.png }
    return data
}

let comment = "Accent Research, LLC logo. Glyphs derived from Aldrich (Copyright 2011 Matt Desmond) and Saira (Copyright 2020 The Saira Project Authors), both SIL Open Font License 1.1, converted to outlines."

let built = buildMonogram()
let grown = built.path
let originX = -grown.boundingBoxOfPath.minX * scale
let mono = place(grown, x: originX, baseline: H, scale: scale)
// The words start a little after each letter's right edge within the words' own height band.
let cap = H * wordSize
let rBaseline = H - bottom * scale
func row(_ text: String, letterBaseline: CGFloat) -> (path: CGPath, maxX: CGFloat, baseline: CGFloat) {
    let textBaseline = letterBaseline - (H - cap) / 2
    let band = mono.intersection(rect(-4000, textBaseline - cap, 8000, textBaseline), using: .winding)
    let made = word(text, x: band.boundingBoxOfPath.maxX + cap * 0.32, baseline: textBaseline, cap: cap)
    return (made.path, made.maxX, textBaseline)
}
let ccent = row("CCENT", letterBaseline: H)
let esearch = row("ESEARCH", letterBaseline: rBaseline)
let llc = word("LLC", x: esearch.maxX + cap * 0.55, baseline: esearch.baseline, cap: cap)
let full = mono.union(ccent.path, using: .winding).union(esearch.path, using: .winding)
    .union(llc.path, using: .winding)
writeSVG(full, "logo.svg", title: "Accent Research LLC", fill: ink)
writeSVG(full, "logo-dark.svg", title: "Accent Research LLC", fill: inkDark)
writeSVG(mono, "logo-monogram.svg", title: "Accent Research", fill: ink)
writeSVG(mono, "logo-monogram-dark.svg", title: "Accent Research", fill: inkDark)

let (square, letters) = tile(mono, size: 64, radius: 14, inset: 7)
writeFile("""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><path fill="\(tileColor)" d="\(svgPathData(square))"/>\
<path fill="\(tileInk)" d="\(svgPathData(letters))"/></svg>

""", "favicon.svg")
print("wrote favicon.svg")
let icon = ico([16, 32, 48].map { ($0, png(mono, pixels: $0, radius: 0.2)) })
try! icon.write(to: URL(fileURLWithPath: outDir).appending(path: "favicon.ico"))
print("wrote favicon.ico (\(icon.count) bytes)")
// iOS rounds the corners itself: a full square.
try! png(mono, pixels: 180, radius: 0).write(to: URL(fileURLWithPath: outDir).appending(path: "apple-touch-icon.png"))
print("wrote apple-touch-icon.png")
