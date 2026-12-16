import pathlib, plistlib, re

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
    pat = re.compile(
        r'private static let clockOrigin = ContinuousClock\.now\s*\n'
        r'\s*static var elapsed: TimeInterval \{.*?\n\s*\}', re.S)
    rep = ('private static let clockOrigin = ProcessInfo.processInfo.systemUptime\n'
           '    static var elapsed: TimeInterval {'
           ' ProcessInfo.processInfo.systemUptime - clockOrigin }')
    s2, n = pat.subn(rep, s)
    print('clock replaced', n)
    return s2

def scanner(s):
    reps = [
      ('if DataScannerViewController.isSupported {',
       'if #available(iOS 16.0, *), DataScannerViewController.isSupported {'),
      ('guard granted, DataScannerViewController.isAvailable else {',
       'guard #available(iOS 16.0, *), granted,'
       ' DataScannerViewController.isAvailable else {'),
      ('private final class InstrumentQRScannerViewController:',
       '@available(iOS 16.0, *)\n'
       'private final class InstrumentQRScannerViewController:'),
    ]
    for a, b in reps:
        print('replace', a[:40], s.count(a))
        s = s.replace(a, b)
    return s

def scrollview(s):
    print('scrollview', s.count('ScrollView {'))
    return s.replace('ScrollView {', 'ScrollView(.vertical, showsIndicators: true) {')

def toolbarmove(s):
    lines = s.split('\n')
    hits = 0
    for i in range(len(lines) - 3):
        if lines[i].strip() != '.toolbar {':
            continue
        a, b = lines[i + 1], lines[i + 2]
        if not (a.strip().startswith('if ') and a.rstrip().endswith('{')):
            continue
        if not (b.strip().startswith('ToolbarItem(') and b.rstrip().endswith('{')):
            continue
        ia = len(a) - len(a.lstrip())
        ib = len(b) - len(b.lstrip())
        lines[i + 1] = ' ' * ia + b.strip()
        lines[i + 2] = ' ' * ib + a.strip()
        hits += 1
    print('toolbar moved', hits)
    return '\n'.join(lines)

def rotation(s):
    lines = s.split('\n')
    hits = 0
    pad = 'if UIDevice.current.userInterfaceIdiom == .pad {'
    rot = 'setNeedsUpdateOfSupportedInterfaceOrientations()'
    for i in range(len(lines) - 1):
        ln = lines[i]
        st = ln.strip()
        nxt = lines[i + 1].strip()
        if (st == pad
                and nxt == rot):
            lines[i] = ln.replace('if UIDevice', 'if #available(iOS 16.0, *), UIDevice')
            hits += 1
        elif (st == rot
                and nxt == 'setNeedsStatusBarAppearanceUpdate()'):
            ind = ln[:len(ln) - len(ln.lstrip())]
            lines[i] = ind + 'if #available(iOS 16.0, *) { ' + st + ' }'
            hits += 1
    print('rotation fixed', hits)
    return '\n'.join(lines)

def autoimport(s):
    call = '        let importing = ProcessInfo.processInfo.arguments'
    call = call + '.contains("--import-mfi-identity")'
    print('autoimport call', s.count(call))
    s = s.replace(call, call + ' || stagedIdentityExists()')
    anchor = '    private func saveIdentityImportResult('
    helper = '    private func stagedIdentityExists() -> Bool {\n'
    helper = helper + '        let fm = FileManager.default\n'
    helper = helper + '        guard let d = fm.urls(for: .documentDirectory, in: .userDomainMask).first else { return false }\n'
    helper = helper + '        let dir = d.appendingPathComponent("IdentityImport", isDirectory: true)\n'
    helper = helper + '        return fm.fileExists(atPath: dir.appendingPathComponent("private.x963").path)\n'
    helper = helper + '    }\n\n'
    print('autoimport helper', s.count(anchor))
    return s.replace(anchor, helper + anchor, 1)

def bundleflags(path):
    with open(path, 'rb') as fh:
        d = plistlib.load(fh)
    d['UIFileSharingEnabled'] = True
    d['LSSupportsOpeningDocumentsInPlace'] = True
    with open(path, 'wb') as fh:
        plistlib.dump(d, fh, fmt=plistlib.FMT_BINARY)
    print('bundle flags set', d['UIFileSharingEnabled'])

patch_text('Tools/generate_project.py', deployment)
patch_text('App/ReceiverViewController.swift', navstack)
patch_text('App/ReceiverViewController.swift', scanner)
patch_text('App/ReceiverViewController.swift', rotation)
patch_text('App/ReceiverViewController.swift', autoimport)
patch_text('App/Kove450RRConnection.swift', clock)
patch_text('App/AppReleaseViews.swift', scrollview)
patch_text('App/AppReleaseViews.swift', toolbarmove)
bundleflags('App/Info.plist')
print('patch done')
