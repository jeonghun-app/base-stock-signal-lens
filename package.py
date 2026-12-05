"""Package the public demo from a fixed list, without environment or deployment files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
root=Path(__file__).resolve().parent
def pack(dst, directory, names):
    with ZipFile(dst,'w',compression=ZIP_DEFLATED) as z:
        for n in names:
            src=directory/n
            if src.is_symlink() or not src.is_file():raise ValueError('Missing public file '+n)
            z.write(src,n)
    with ZipFile(dst) as z:
        if z.testzip() or sorted(z.namelist())!=sorted(names):raise RuntimeError('Bad release zip')
if __name__=='__main__':
    (root/'release').mkdir(exist_ok=True)
    assets=['index.html','styles.css','capture.json','demo.mp4']
    pack(root/'web/source.zip',root,['README.md','lens.py','test_lens.py','package.py','media/render.py','web/build.py']+['web/'+k for k in assets])
    pack(root/'release/site.zip', root/'web',assets+['source.zip'])
