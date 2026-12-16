import pathlib, re

def patch_text(path, fn):
    p = pathlib.Path(path)
    old = p.read_text()
    new = fn(old)
    p.write_text(new)
    print(path, 'changed' if new != old else 'unchanged')

def deployment(s):
    out = []
    for ln in s.splitlines():
        if 'IPHONEOS_DEPLOYMENT_TARGET' in ln and '16.0' in ln:
            ln = ln.replace('16.0', '15.0')
        out.append(ln)
    return '\n'.join(out) + '\n'

def navstack(s):
    print('navstack before', s.count('NavigationStack {'))
    return s.replace('NavigationStack {', 'NavigationView {')

def clock(s):
    pat = re.compile(r'private static let clockOrigin = ContinuousClock\.now\s*\n\s*static var elapsed: TimeInterval \{.*?\n\s*\}', re.S)
    rep = 'private static let clockOrigin = ProcessInfo.processInfo.systemUptime\n    static var elapsed: TimeInterval { ProcessInfo.processInfo.systemUptime - clockOrigin }'
    s2, n = pat.subn(rep, s)
    print('clock replaced', n)
    return s2

def scanner(s):
    reps = [
        ('if DataScannerViewController.isSupported {', 'if #available(iOS 16.0, *), DataScannerViewController.isSupported {'),
        ('guard granted, DataScannerViewController.isAvailable else {', 'guard #available(iOS 16.0, *), granted, DataScannerViewController.isAvailable else {'),
        ('private final class InstrumentQRScannerViewController:', '@available(iOS 16.0, *)\nprivate final class InstrumentQRScannerViewController:'),
    ]
    for a, b in reps:
        print('replace', a[:44], s.count(a))
        s = s.replace(a, b)
    return s

def scrollview(s):
    print('scrollview', s.count('ScrollView {'))
    return s.replace('ScrollView {', 'ScrollView(.vertical, showsIndicators: true) {')

patch_text('Tools/generate_project.py', deployment)
patch_text('App/ReceiverViewController.swift', navstack)
patch_text('App/ReceiverViewController.swift', scanner)
patch_text('App/Kove450RRConnection.swift', clock)
patch_text('App/AppReleaseViews.swift', scrollview)
print('patch done')
