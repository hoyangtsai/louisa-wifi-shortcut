"""拆開簽好的捷徑（macOS），確認動作和我們產生的完全相同。用法：verify_signed.py unsigned signed"""
import plistlib, struct, subprocess, sys, tempfile, os
unsigned, signed = sys.argv[1:]
d = open(signed, "rb").read()
assert d[:4] == b"AEA1", "not a signed shortcut"
n = struct.unpack("<I", d[8:12])[0]
certs = plistlib.loads(d[12:12 + n])["SigningCertificateChain"]
run = lambda *a, **k: subprocess.run(a, check=True, **k)
with tempfile.TemporaryDirectory() as t:
    f = lambda x: os.path.join(t, x)
    open(f("cert.der"), "wb").write(certs[0])
    cert = run("openssl", "x509", "-inform", "der", "-in", f("cert.der"), "-noout", "-issuer", "-enddate", capture_output=True, text=True).stdout
    print(cert)
    assert "Apple" in cert, "not signed by an Apple-issued certificate"
    with open(f("pub.pem"), "wb") as o: run("openssl", "x509", "-inform", "der", "-in", f("cert.der"), "-noout", "-pubkey", stdout=o)
    run("aea", "decrypt", "-i", signed, "-o", f("a.aar"), "-sign-pub", f("pub.pem"))
    os.mkdir(f("out")); run("aa", "extract", "-i", f("a.aar"), "-d", f("out"))
    got = plistlib.load(open(f("out/Shortcut.wflow"), "rb"))
want = plistlib.load(open(unsigned, "rb"))
assert got["WFWorkflowActions"] == want["WFWorkflowActions"], "signed shortcut does not match the build"
print("OK: signed file has the same", len(want["WFWorkflowActions"]), "actions")
