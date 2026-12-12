#!/usr/bin/env python3
"""Upload files to spsangha/kw-assets (main) under a folder, ONE commit per call, with the
GitHub Git Data API (blobs -> tree -> commit -> ref). Never touches the local kw-assets clone.
usage: up_kwa.py <repo_folder> <message> <file>[=<name>] ...   (files are deleted after upload if DEL=1)"""
import sys, os, json, base64, subprocess, tempfile, time

REPO = os.environ.get('KWA_REPO', 'spsangha/kw-assets'); BR = os.environ.get('KWA_BRANCH', 'main')
TRAILER = '\n\nCo-authored-by: Perplexity <noreply@perplexity.ai>'


def api(path, body=None, method=None):
    cmd = ['gh', 'api', 'repos/%s/%s' % (REPO, path)]
    tf = None
    if body is not None:
        tf = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json', dir=os.environ.get('TMPD', '/tmp'))
        json.dump(body, tf); tf.close()
        cmd += ['--input', tf.name, '-X', method or 'POST']
    for k in range(4):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0:
            break
        time.sleep(3 + 5 * k)
    if tf:
        os.unlink(tf.name)
    if r.returncode != 0:
        raise RuntimeError('%s: %s' % (path, r.stderr[:300] + r.stdout[:300]))
    return json.loads(r.stdout or '{}')


def blob(path):
    tf = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json', dir=os.environ.get('TMPD', '/tmp'))
    tf.write('{"encoding":"base64","content":"')
    with open(path, 'rb') as f:
        while True:
            b = f.read(3 * 1 << 20)
            if not b:
                break
            tf.write(base64.b64encode(b).decode())
    tf.write('"}'); tf.close()
    for k in range(4):
        r = subprocess.run(['gh', 'api', 'repos/%s/git/blobs' % REPO, '--input', tf.name, '-X', 'POST'], capture_output=True, text=True)
        if r.returncode == 0:
            break
        time.sleep(3 + 5 * k)
    os.unlink(tf.name)
    if r.returncode != 0:
        raise RuntimeError('blob %s: %s' % (path, r.stderr[:300]))
    return json.loads(r.stdout)['sha']


def main():
    folder, msg = sys.argv[1].strip('/'), sys.argv[2]
    items = []
    for a in sys.argv[3:]:
        p, _, n = a.partition('=')
        items.append((p, n or os.path.basename(p)))
    tree = [{'path': '%s/%s' % (folder, n), 'mode': '100644', 'type': 'blob', 'sha': blob(p)} for p, n in items]
    for k in range(4):
        head = api('git/ref/heads/%s' % BR)['object']['sha']
        base = api('git/commits/%s' % head)['tree']['sha']
        t = api('git/trees', {'base_tree': base, 'tree': tree})['sha']
        c = api('git/commits', {'message': msg + TRAILER, 'tree': t, 'parents': [head],
                                'author': {'name': 'spsangha', 'email': '359144621+spsangha@users.noreply.github.com'}})['sha']
        try:
            api('git/refs/heads/%s' % BR, {'sha': c, 'force': False}, 'PATCH')
            break
        except RuntimeError as e:      # someone else pushed in between -> rebase on the new head
            if k == 3:
                raise
            time.sleep(2)
    if os.environ.get('DEL') == '1':
        for p, _ in items:
            os.remove(p)
    print('uploaded %d files -> %s/%s @%s' % (len(items), REPO, folder, c[:7]))


if __name__ == '__main__':
    main()
