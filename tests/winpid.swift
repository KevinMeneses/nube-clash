// Ventanas de un proceso (el REAPER propio de la prueba): swift tests/winpid.swift <pid>
// Escribe "id x y ancho alto titulo" por ventana visible (puntos de pantalla). No necesita los titulos para la posicion.
import CoreGraphics
let pid = Int(CommandLine.arguments[1])!
let l = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as! [[String: Any]]
for w in l where (w[kCGWindowOwnerPID as String] as? Int) == pid {
    let b = w[kCGWindowBounds as String] as! [String: Double]
    let n = (w[kCGWindowName as String] as? String) ?? ""
    print(w[kCGWindowNumber as String]!, Int(b["X"]!), Int(b["Y"]!), Int(b["Width"]!), Int(b["Height"]!), n)
}
