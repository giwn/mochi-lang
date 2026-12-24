# mochi_lexer.py
# 第 1 階段：詞法分析 (Lexical Analysis)
# 把原始碼字串切成一個個 token，例如  x := 3 + 4  ->  ID ASSIGN_NEW NUMBER PLUS NUMBER

import ply.lex as lex

# 保留字：長得像 ID，但有特殊意義
reserved = {
    'say':    'SAY',      # 印出
    'if':     'IF',
    'else':   'ELSE',
    'while':  'WHILE',
    'for':    'FOR',
    'in':     'IN',
    'by':     'BY',       # 範圍的間隔  0..10 by 2
    'repeat': 'REPEAT',   # 新語法：repeat 3 { ... }
    'fn':     'FN',       # 定義函式
    'give':   'GIVE',     # 回傳值 (return)
    'and':    'AND',
    'or':     'OR',
    'not':    'NOT',
    'true':   'TRUE',
    'false':  'FALSE',
}

tokens = [
    'NUMBER', 'STRING', 'ID',
    'ASSIGN_NEW',            # :=   宣告新變數
    'ASSIGN',                # =    改變已存在的變數
    'PLUS_EQ', 'MINUS_EQ',   # +=  -=
    'PLUS', 'MINUS', 'TIMES', 'DIVIDE', 'MOD',
    'EQ', 'NE', 'LT', 'GT', 'LE', 'GE',
    'LPAREN', 'RPAREN', 'LBRACE', 'RBRACE', 'LBRACKET', 'RBRACKET',
    'COMMA',
    'DOTDOT',                # ..   範圍  1..5
    'PUSH',                  # <<   把元素放進 list
    'PIPE',                  # |>   鏈式呼叫  x |> f |> g
] + list(reserved.values())

# 簡單的 token 直接用正規表示式字串
# (PLY 會把較長的 pattern 排前面，所以 := 會比 = 先被比對)
t_ASSIGN_NEW = r':='
t_PLUS_EQ    = r'\+='
t_MINUS_EQ   = r'-='
t_EQ         = r'=='
t_NE         = r'!='
t_LE         = r'<='
t_GE         = r'>='
t_PUSH       = r'<<'
t_PIPE       = r'\|>'
t_DOTDOT     = r'\.\.'
t_ASSIGN     = r'='
t_LT         = r'<'
t_GT         = r'>'
t_PLUS       = r'\+'
t_MINUS      = r'-'
t_TIMES      = r'\*'
t_DIVIDE     = r'/'
t_MOD        = r'%'
t_LPAREN     = r'\('
t_RPAREN     = r'\)'
t_LBRACE     = r'\{'
t_RBRACE     = r'\}'
t_LBRACKET   = r'\['
t_RBRACKET   = r'\]'
t_COMMA      = r','

# 空白和 tab 直接忽略
t_ignore = ' \t\r'


# 註解：# 到行尾；/* ... */ 可跨多行。註解不產生 token，直接丟掉
def t_BLOCK_COMMENT(t):
    r'/\*(.|\n)*?\*/'
    t.lexer.lineno += t.value.count('\n')


def t_COMMENT(t):
    r'\#.*'
    pass


# 數字：有小數點就是 float，否則 int
# 小數一定要「數字.數字」，所以 1..5 會被切成 1  ..  5，不會變成 1. 和 .5
def t_NUMBER(t):
    r'\d+\.\d+|\d+'
    t.value = float(t.value) if '.' in t.value else int(t.value)
    return t


def t_STRING(t):
    r'"([^"\\\n]|\\.)*"'
    s = t.value[1:-1]                      # 去掉前後的雙引號
    s = (s.replace('\\n', '\n').replace('\\t', '\t')
          .replace('\\"', '"').replace('\\\\', '\\'))
    t.value = s
    return t


# 識別字 (變數名、函式名)；如果剛好是保留字就換成對應的 token 種類
def t_ID(t):
    r'[A-Za-z_][A-Za-z_0-9]*'
    t.type = reserved.get(t.value, 'ID')
    return t


# 換行不產生 token，但要記錄行號，報錯時才知道在第幾行
def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)


def t_error(t):
    raise SyntaxError(f"line {t.lexer.lineno}: unknown character {t.value[0]!r}")


def make_lexer():
    return lex.lex()


def dump_tokens(source):
    """把 token 一個個印出來，上台展示「第 1 階段」用"""
    lexer = make_lexer()
    lexer.input(source)
    for tok in lexer:
        print(f"  line {tok.lineno:<3} {tok.type:<11} {tok.value!r}")
