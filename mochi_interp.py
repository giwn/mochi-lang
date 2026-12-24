# mochi_interp.py
# 第 3 階段：執行 (tree-walking interpreter)
# 從 AST 的根開始，一個節點一個節點「走」下去並執行。
# 每種節點 (decl, if, while ...) 在 exec_stmt / eval_expr 裡各有一段處理。

from mochi_parser import Node


class MochiError(Exception):
    """執行期錯誤 (runtime error)，會帶行號"""
    def __init__(self, line, msg):
        super().__init__(f"line {line}: {msg}")


class GiveSignal(Exception):
    """give (return) 用例外跳出函式"""
    def __init__(self, value):
        self.value = value


class Env:
    """變數表 (symbol table)。每個 { } 區塊一層，找不到就往外層 (parent) 找"""
    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent

    def declare(self, name, value, line):
        if name in self.vars:
            raise MochiError(line, f"variable {name} is already declared (use = to change it)")
        self.vars[name] = value

    def find(self, name):
        env = self
        while env is not None:
            if name in env.vars:
                return env
            env = env.parent
        return None

    def get(self, name, line):
        env = self.find(name)
        if env is None:
            raise MochiError(line, f"variable {name} is not declared (declare it first with {name} := ...)")
        return env.vars[name]

    def set(self, name, value, line):
        env = self.find(name)
        if env is None:
            raise MochiError(line, f"variable {name} is not declared, cannot change it with = (declare it with :=)")
        env.vars[name] = value


class Function:
    """使用者用 fn 定義的函式"""
    def __init__(self, name, params, body, env):
        self.name, self.params, self.body, self.env = name, params, body, env


def show(v, inner=False):
    """把值轉成要印出的文字"""
    if v is None:
        return 'none'
    if v is True:
        return 'true'
    if v is False:
        return 'false'
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, list):
        return '[' + ', '.join(show(x, True) for x in v) + ']'
    if isinstance(v, str) and inner:
        return f'"{v}"'
    if isinstance(v, Function):
        return f'<fn {v.name}>'
    return str(v)


def _need_list(name, args, line):
    if len(args) != 1 or not isinstance(args[0], (list, str)):
        raise MochiError(line, f"{name}() needs one list or string")
    return args[0]


# 內建函式：名字 -> (參數 list, 行號) -> 回傳值
BUILTINS = {
    'len':     lambda a, ln: len(_need_list('len', a, ln)),
    'sum':     lambda a, ln: sum(_need_list('sum', a, ln)),
    'max':     lambda a, ln: max(_need_list('max', a, ln)),
    'min':     lambda a, ln: min(_need_list('min', a, ln)),
    'sort':    lambda a, ln: sorted(_need_list('sort', a, ln)),
    'reverse': lambda a, ln: list(reversed(_need_list('reverse', a, ln))),
    'upper':   lambda a, ln: str(a[0]).upper(),
    'str':     lambda a, ln: show(a[0]),
    'int':     lambda a, ln: int(a[0]),
    'ask':     lambda a, ln: input(show(a[0]) if a else ''),
}


class Interpreter:
    def __init__(self):
        self.globals = Env()

    def run(self, program):
        self.exec_block(program.kids[0], self.globals)

    # ---------- 敘述 ----------

    def exec_block(self, stmts, env):
        for s in stmts:
            self.exec_stmt(s, env)

    def exec_stmt(self, n, env):
        k = n.kind
        if k == 'decl':                                  # x := 5
            name, expr = n.kids
            env.declare(name, self.eval(expr, env), n.line)
        elif k == 'assign':                              # x = 6
            name, expr = n.kids
            env.set(name, self.eval(expr, env), n.line)
        elif k == 'setindex':                            # a[0] = 9
            name, idx, expr = n.kids
            lst = env.get(name, n.line)
            i = self.eval(idx, env)
            self._check_index(lst, i, n.line)
            lst[i] = self.eval(expr, env)
        elif k == 'push':                                # a << 4
            name, expr = n.kids
            lst = env.get(name, n.line)
            if not isinstance(lst, list):
                raise MochiError(n.line, f"<< only works on a list, {name} is not a list")
            lst.append(self.eval(expr, env))
        elif k == 'say':                                 # say a, b
            print(' '.join(show(self.eval(e, env)) for e in n.kids[0]))
        elif k == 'if':
            cond, then_block, else_part = n.kids
            if self.eval(cond, env):
                self.exec_stmt(then_block, env)
            elif else_part is not None:
                self.exec_stmt(else_part, env)           # else 區塊或下一個 if
        elif k == 'block':
            self.exec_block(n.kids[0], Env(env))         # 每個 { } 開一層新的變數表
        elif k == 'while':
            cond, body = n.kids
            while self.eval(cond, env):
                self.exec_stmt(body, env)
        elif k == 'for':                                 # for i in 1..5 { }
            var, seq_expr, body = n.kids
            seq = self.eval(seq_expr, env)
            if not isinstance(seq, (list, str)):
                raise MochiError(n.line, "for ... in needs a list, a range or a string")
            for item in list(seq):
                loop_env = Env(env)
                loop_env.declare(var, item, n.line)
                self.exec_block(body.kids[0], loop_env)
        elif k == 'repeat':                              # repeat 3 { }
            times, body = n.kids
            count = self.eval(times, env)
            if not isinstance(count, int):
                raise MochiError(n.line, "repeat needs an integer")
            for _ in range(count):
                self.exec_stmt(body, env)
        elif k == 'fn':
            name, params, body = n.kids
            env.declare(name, Function(name, params, body, env), n.line)
        elif k == 'give':
            raise GiveSignal(self.eval(n.kids[0], env))
        elif k == 'exprstmt':
            self.eval(n.kids[0], env)
        else:
            raise MochiError(n.line, f"unknown statement {k}")

    # ---------- 運算式 ----------

    def eval(self, n, env):
        k = n.kind
        if k == 'const':
            return n.kids[0]
        if k == 'var':
            return env.get(n.kids[0], n.line)
        if k == 'list':
            return [self.eval(e, env) for e in n.kids[0]]
        if k == 'neg':
            v = self.eval(n.kids[0], env)
            if not isinstance(v, (int, float)) or isinstance(v, bool):
                raise MochiError(n.line, "minus sign only works on numbers")
            return -v
        if k == 'not':
            return not self.eval(n.kids[0], env)
        if k == 'binop':
            return self.binop(n, env)
        if k == 'range':
            return self.make_range(n, env)
        if k == 'index':
            seq = self.eval(n.kids[0], env)
            i = self.eval(n.kids[1], env)
            self._check_index(seq, i, n.line)
            return seq[i]
        if k == 'call':
            return self.call(n, env)
        raise MochiError(n.line, f"unknown expression {k}")

    def binop(self, n, env):
        op, left, right = n.kids
        # and / or 短路：左邊就能決定答案時，右邊不算
        if op == 'and':
            return bool(self.eval(left, env)) and bool(self.eval(right, env))
        if op == 'or':
            return bool(self.eval(left, env)) or bool(self.eval(right, env))
        a = self.eval(left, env)
        b = self.eval(right, env)
        try:
            if op == '+':
                if isinstance(a, str) or isinstance(b, str):
                    return show(a) + show(b)            # "x = " + 5  ->  "x = 5"
                return a + b
            if op == '-':
                return a - b
            if op == '*':
                return a * b
            if op == '/':
                if b == 0:
                    raise MochiError(n.line, "division by zero")
                q = a / b
                return int(q) if q.is_integer() else q  # 6 / 2 -> 3，7 / 2 -> 3.5
            if op == '%':
                if b == 0:
                    raise MochiError(n.line, "modulo by zero")
                return a % b
            if op == '==':
                return a == b
            if op == '!=':
                return a != b
            if op == '<':
                return a < b
            if op == '>':
                return a > b
            if op == '<=':
                return a <= b
            if op == '>=':
                return a >= b
        except TypeError:
            raise MochiError(n.line, f"cannot do {op} on {show(a, True)} and {show(b, True)}")
        raise MochiError(n.line, f"unknown operator {op}")

    def make_range(self, n, env):
        start, end, step_expr = n.kids
        a, b = self.eval(start, env), self.eval(end, env)
        if not (isinstance(a, int) and isinstance(b, int)):
            raise MochiError(n.line, "both sides of .. must be integers")
        if step_expr is None:
            step = 1 if a <= b else -1                    # 5..1 會自動倒數
        else:
            step = self.eval(step_expr, env)
            if not isinstance(step, int) or step == 0:
                raise MochiError(n.line, "by needs a non-zero integer")
        # 包含結尾：1..5 是 [1, 2, 3, 4, 5]
        return list(range(a, b + (1 if step > 0 else -1), step))

    def call(self, n, env):
        name, arg_nodes = n.kids
        args = [self.eval(a, env) for a in arg_nodes]
        f_env = env.find(name)
        if f_env is not None:
            f = f_env.vars[name]
            if not isinstance(f, Function):
                raise MochiError(n.line, f"{name} is not a function")
            if len(args) != len(f.params):
                raise MochiError(n.line, f"{name}() needs {len(f.params)} argument(s), got {len(args)}")
            local = Env(f.env)                           # 函式自己的一層變數表
            for p, v in zip(f.params, args):
                local.declare(p, v, n.line)
            try:
                self.exec_block(f.body.kids[0], local)
            except GiveSignal as g:
                return g.value
            return None
        if name in BUILTINS:
            try:
                return BUILTINS[name](args, n.line)
            except MochiError:
                raise
            except (TypeError, ValueError, IndexError) as e:
                raise MochiError(n.line, f"wrong use of {name}(): {e}")
        raise MochiError(n.line, f"no function named {name}")

    @staticmethod
    def _check_index(seq, i, line):
        if not isinstance(seq, (list, str)):
            raise MochiError(line, "only a list or a string can use [ ]")
        if not isinstance(i, int) or isinstance(i, bool):
            raise MochiError(line, "index must be an integer")
        if not -len(seq) <= i < len(seq):
            raise MochiError(line, f"index {i} out of range (length is {len(seq)})")
