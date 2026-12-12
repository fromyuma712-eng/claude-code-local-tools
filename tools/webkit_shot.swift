// HTML を WebKit（Safari の描画エンジン）で画面外に描き、画像と body の data-status・エラーを出す。
// 使い方: swift tools/webkit_shot.swift page.html out.png [進行0-1]
import AppKit
import WebKit
let a = CommandLine.arguments
let page = URL(fileURLWithPath: a[1]), out = URL(fileURLWithPath: a[2])
class D: NSObject, WKNavigationDelegate {
  let web: WKWebView; let win: NSWindow
  override init() {
    let cfg = WKWebViewConfiguration()
    cfg.userContentController.addUserScript(WKUserScript(source: "window.__err=[];addEventListener('error',e=>__err.push(String(e.message)));const o=console.error;console.error=(...x)=>{__err.push(x.join(' '));o(...x)}", injectionTime: .atDocumentStart, forMainFrameOnly: true))
    let r = NSRect(x: 0, y: 0, width: 820, height: 1000)
    web = WKWebView(frame: r, configuration: cfg)
    win = NSWindow(contentRect: r, styleMask: [.borderless], backing: .buffered, defer: false)
    win.contentView = web
    super.init(); web.navigationDelegate = self
  }
  func webView(_ w: WKWebView, didFinish n: WKNavigation!) {
    let scroll = a.count > 3 ? "scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*\(a[3]));dispatchEvent(new Event('scroll'));" : ""
    web.evaluateJavaScript(scroll + "1") { _, _ in
      DispatchQueue.main.asyncAfter(deadline: .now() + 4) {
        self.web.takeSnapshot(with: nil) { img, _ in
          if let t = img?.tiffRepresentation, let rep = NSBitmapImageRep(data: t) { try? rep.representation(using: .png, properties: [:])!.write(to: out) }
          self.web.evaluateJavaScript("JSON.stringify({status:document.body.dataset.status,err:window.__err})") { r, _ in print(r ?? "nil"); exit(0) }
        }
      }
    }
  }
}
let app = NSApplication.shared
let d = D()
d.web.loadFileURL(page, allowingReadAccessTo: page.deletingLastPathComponent())
DispatchQueue.main.asyncAfter(deadline: .now() + 40) { print("timeout"); exit(1) }
app.run()
