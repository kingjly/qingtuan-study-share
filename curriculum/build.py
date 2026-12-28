from .core import Library
from . import chinese,math,english,english_challenge,math_challenge,chinese_challenge,autumn

def build():
    lib=Library()
    lib.extra.update(english_challenge.build())
    lib.extra.update(math_challenge.build())
    lib.extra.update(chinese_challenge.build())
    autumn.build(lib)
    for source in (chinese,math,english):
        source.build(lib)
    lib.rounds=autumn.rounds(lib)
    lib.write()
    return lib
if __name__=="__main__":
    build()

