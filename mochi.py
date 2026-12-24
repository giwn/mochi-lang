# mochi.py  —  Mochi 語言的主程式
#
# 用法：
#   python mochi.py 程式.mochi            執行程式
#   python mochi.py 程式.mochi --tokens   只看第 1 階段 (lexer) 切出的 token
#   python mochi.py 程式.mochi --ast      只看第 2 階段 (parser) 建出的語法樹
#   python mochi.py 程式.mochi --all      三個階段全部印出來 (上台展示用)

import os
import sys

# 讓 Python 一定找得到同一個資料夾裡的 mochi_*.py 和 ply/
# (隨身碟版用的免安裝 Python 不會自動把程式所在的資料夾加進搜尋路徑)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mochi_lexer import dump_tokens
from mochi_parser import parse, dump_ast
from mochi_interp import Interpreter, MochiError, GiveSignal


def main():
    if len(sys.argv) < 2:
        print("usage: python mochi.py program.mochi [--tokens | --ast | --all]")
        return 1

    path = sys.argv[1]
    flags = set(sys.argv[2:])
    try:
        with open(path, encoding='utf-8') as f:
            source = f.read()
    except OSError:
        print(f"file not found: {path}")
        return 1

    try:
        if '--tokens' in flags or '--all' in flags:
            print("===== 1. Lexer: tokens =====")
            dump_tokens(source)
        tree = parse(source)
        if '--ast' in flags or '--all' in flags:
            print("===== 2. Parser: abstract syntax tree (AST) =====")
            dump_ast(tree)
        if flags & {'--tokens', '--ast'} and '--all' not in flags:
            return 0
        if '--all' in flags:
            print("===== 3. Interpreter: output =====")
        Interpreter().run(tree)
    except SyntaxError as e:
        print(f"[Syntax error] {e}")
        return 1
    except MochiError as e:
        print(f"[Runtime error] {e}")
        return 1
    except GiveSignal:
        print("[Runtime error] give can only be used inside a fn")
        return 1
    except RecursionError:
        print("[Runtime error] recursion too deep (a function may keep calling itself)")
        return 1
    return 0


if __name__ == '__main__':
    # 讓 Windows 的命令列也能正確顯示中文
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
    sys.exit(main())
