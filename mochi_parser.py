# mochi_parser.py
# 第 2 階段：語法分析 (Syntax Analysis / Parsing)
# 用 PLY 的 yacc (LALR(1) parser)，依照下面每個 p_ 函式 docstring 裡的文法規則，
# 把 token 串組成一棵「抽象語法樹 AST」。

import ply.yacc as yacc
from mochi_lexer import tokens, make_lexer   # noqa: F401  (yacc 需要 tokens 這個名字)


class Node:
    """AST 節點。kind 是種類 (例如 'if', 'binop')，kids 是子節點，line 是原始碼行號"""
    __slots__ = ('kind', 'kids', 'line')

    def __init__(self, kind, *kids, line=0):
        self.kind = kind
        self.kids = kids
        self.line = line

    def __repr__(self):
        return f"Node({self.kind!r}, line={self.line})"


# 運算子優先順序：越下面越優先 (越早結合)
# 例：1 + 2 * 3  ->  1 + (2 * 3)，因為 TIMES 在 PLUS 下面
precedence = (
    ('left', 'PIPE'),                              # x |> f |> g   最後才做
    ('left', 'OR'),
    ('left', 'AND'),
    ('right', 'NOT'),
    ('nonassoc', 'EQ', 'NE', 'LT', 'GT', 'LE', 'GE'),
    ('nonassoc', 'DOTDOT'),                        # 1..n+1  ->  1..(n+1)
    ('nonassoc', 'BY'),
    ('left', 'PLUS', 'MINUS'),
    ('left', 'TIMES', 'DIVIDE', 'MOD'),
    ('right', 'UMINUS'),                           # 負號  -x
    ('left', 'LBRACKET'),                          # a[0]  索引最優先
)

# ---------------- 程式與區塊 ----------------

def p_program(p):
    'program : stmt_list'
    p[0] = Node('program', p[1])


def p_stmt_list(p):
    '''stmt_list : stmt_list stmt
                 | empty'''
    if len(p) == 3:
        p[0] = p[1] + [p[2]]
    else:
        p[0] = []


def p_empty(p):
    'empty :'
    pass


def p_block(p):
    'block : LBRACE stmt_list RBRACE'
    p[0] = Node('block', p[2], line=p.lineno(1))

# ---------------- 敘述 (statements) ----------------

def p_stmt_decl(p):
    'stmt : ID ASSIGN_NEW expr'
    p[0] = Node('decl', p[1], p[3], line=p.lineno(1))          # x := 5


def p_stmt_assign(p):
    'stmt : ID ASSIGN expr'
    p[0] = Node('assign', p[1], p[3], line=p.lineno(1))        # x = 6


def p_stmt_assign_op(p):
    '''stmt : ID PLUS_EQ expr
            | ID MINUS_EQ expr'''
    op = '+' if p[2] == '+=' else '-'
    # x += 1  直接改寫成  x = x + 1  (語法糖 syntactic sugar)
    line = p.lineno(1)
    p[0] = Node('assign', p[1],
                Node('binop', op, Node('var', p[1], line=line), p[3], line=line),
                line=line)


def p_stmt_set_index(p):
    'stmt : ID LBRACKET expr RBRACKET ASSIGN expr'
    p[0] = Node('setindex', p[1], p[3], p[6], line=p.lineno(1))   # a[0] = 9


def p_stmt_push(p):
    'stmt : ID PUSH expr'
    p[0] = Node('push', p[1], p[3], line=p.lineno(1))          # a << 4


def p_stmt_say(p):
    'stmt : SAY expr_list'
    p[0] = Node('say', p[2], line=p.lineno(1))                 # say "x =", x


def p_stmt_if(p):
    'stmt : IF expr block else_part'
    p[0] = Node('if', p[2], p[3], p[4], line=p.lineno(1))


def p_else_part(p):
    '''else_part : ELSE block
                 | ELSE stmt_if_only
                 | empty'''
    p[0] = p[2] if len(p) == 3 else None


def p_stmt_if_only(p):
    'stmt_if_only : IF expr block else_part'
    # 讓 else if ... 可以一直串下去
    p[0] = Node('if', p[2], p[3], p[4], line=p.lineno(1))


def p_stmt_while(p):
    'stmt : WHILE expr block'
    p[0] = Node('while', p[2], p[3], line=p.lineno(1))


def p_stmt_for(p):
    'stmt : FOR ID IN expr block'
    p[0] = Node('for', p[2], p[4], p[5], line=p.lineno(1))     # for i in 1..5 { }


def p_stmt_repeat(p):
    'stmt : REPEAT expr block'
    p[0] = Node('repeat', p[2], p[3], line=p.lineno(1))        # repeat 3 { }


def p_stmt_fn(p):
    'stmt : FN ID LPAREN params RPAREN block'
    p[0] = Node('fn', p[2], p[4], p[6], line=p.lineno(1))


def p_params(p):
    '''params : param_list
              | empty'''
    p[0] = p[1] if p[1] is not None else []


def p_param_list(p):
    '''param_list : param_list COMMA ID
                  | ID'''
    p[0] = p[1] + [p[3]] if len(p) == 4 else [p[1]]


def p_stmt_give(p):
    'stmt : GIVE expr'
    p[0] = Node('give', p[2], line=p.lineno(1))                # 回傳值


def p_stmt_call(p):
    'stmt : call'
    p[0] = Node('exprstmt', p[1], line=p[1].line)              # 單獨呼叫函式

# ---------------- 運算式 (expressions) ----------------

def p_expr_list(p):
    '''expr_list : expr_list COMMA expr
                 | expr'''
    p[0] = p[1] + [p[3]] if len(p) == 4 else [p[1]]


def p_args(p):
    '''args : expr_list
            | empty'''
    p[0] = p[1] if p[1] is not None else []


def p_expr_binop(p):
    '''expr : expr PLUS expr
            | expr MINUS expr
            | expr TIMES expr
            | expr DIVIDE expr
            | expr MOD expr
            | expr EQ expr
            | expr NE expr
            | expr LT expr
            | expr GT expr
            | expr LE expr
            | expr GE expr
            | expr AND expr
            | expr OR expr'''
    p[0] = Node('binop', p[2], p[1], p[3], line=p.lineno(2))


def p_expr_not(p):
    'expr : NOT expr'
    p[0] = Node('not', p[2], line=p.lineno(1))


def p_expr_uminus(p):
    'expr : MINUS expr %prec UMINUS'
    p[0] = Node('neg', p[2], line=p.lineno(1))


def p_expr_range(p):
    '''expr : expr DOTDOT expr
            | expr DOTDOT expr BY expr'''
    step = p[5] if len(p) == 6 else None
    p[0] = Node('range', p[1], p[3], step, line=p.lineno(2))


def p_expr_pipe(p):
    '''expr : expr PIPE ID
            | expr PIPE ID LPAREN args RPAREN'''
    # x |> f        就是  f(x)
    # x |> f(a, b)  就是  f(x, a, b)
    extra = p[5] if len(p) == 7 else []
    p[0] = Node('call', p[3], [p[1]] + extra, line=p.lineno(2))


def p_expr_index(p):
    'expr : expr LBRACKET expr RBRACKET'
    p[0] = Node('index', p[1], p[3], line=p.lineno(2))


def p_expr_group(p):
    'expr : LPAREN expr RPAREN'
    p[0] = p[2]


def p_expr_list_literal(p):
    'expr : LBRACKET args RBRACKET'
    p[0] = Node('list', p[2], line=p.lineno(1))


def p_expr_call(p):
    'expr : call'
    p[0] = p[1]


def p_call(p):
    'call : ID LPAREN args RPAREN'
    p[0] = Node('call', p[1], p[3], line=p.lineno(1))


def p_expr_number(p):
    '''expr : NUMBER
            | STRING'''
    p[0] = Node('const', p[1], line=p.lineno(1))


def p_expr_bool(p):
    '''expr : TRUE
            | FALSE'''
    p[0] = Node('const', p[1] == 'true', line=p.lineno(1))


def p_expr_var(p):
    'expr : ID'
    p[0] = Node('var', p[1], line=p.lineno(1))


def p_error(tok):
    if tok is None:
        raise SyntaxError("unexpected end of program: maybe a missing } or )")
    raise SyntaxError(f"line {tok.lineno}: syntax error, did not expect {tok.value!r} here")


# write_tables=False / debug=False：不要在資料夾裡產生 parsetab.py、parser.out
_parser = yacc.yacc(write_tables=False, debug=False)


def parse(source):
    return _parser.parse(source, lexer=make_lexer())


def dump_ast(node, indent=0):
    """把 AST 用縮排印出來，上台展示「第 2 階段」用"""
    pad = '  ' * indent
    if isinstance(node, Node):
        print(f"{pad}{node.kind}")
        for kid in node.kids:
            dump_ast(kid, indent + 1)
    elif isinstance(node, list):
        if not node:
            print(f"{pad}[]")
        for item in node:
            dump_ast(item, indent)
    elif node is None:
        print(f"{pad}-")
    else:
        print(f"{pad}{node!r}")
