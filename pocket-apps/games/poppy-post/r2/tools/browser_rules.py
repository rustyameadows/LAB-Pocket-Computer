"""Emit JavaScript for this game's small, audited shared rules and display list."""
import ast
from pathlib import Path
import json

OPS={ast.Add:'+',ast.Sub:'-',ast.Mult:'*',ast.Div:'/',ast.Mod:'%',ast.Lt:'<',ast.Gt:'>',ast.LtE:'<=',ast.GtE:'>=',ast.Eq:'===',ast.NotEq:'!=='}
def expr(n):
    if isinstance(n,ast.Constant): return json.dumps(n.value)
    if isinstance(n,ast.Name): return n.id
    if isinstance(n,ast.Subscript): return expr(n.value)+'['+expr(n.slice)+']'
    if isinstance(n,(ast.Tuple,ast.List)): return '['+','.join(map(expr,n.elts))+']'
    if isinstance(n,ast.BoolOp): return '('+(' && ' if isinstance(n.op,ast.And) else ' || ').join(map(expr,n.values))+')'
    if isinstance(n,ast.BinOp):
        if isinstance(n.op,ast.FloorDiv):return 'Math.floor('+expr(n.left)+' / '+expr(n.right)+')'
        return '('+expr(n.left)+OPS[type(n.op)]+expr(n.right)+')'
    if isinstance(n,ast.UnaryOp):return '('+('!' if isinstance(n.op,ast.Not) else '-')+expr(n.operand)+')'
    if isinstance(n,ast.Compare):
        assert len(n.ops)==1
        return '('+expr(n.left)+OPS[type(n.ops[0])]+expr(n.comparators[0])+')'
    if isinstance(n,ast.Call):
        args=','.join(map(expr,n.args))
        if isinstance(n.func,ast.Attribute):
            var=expr(n.func.value)
            if n.func.attr=='append':return var+'.push('+args+')'
            if n.func.attr=='pop':return var+('.shift()' if args=='0' else '.pop()')
        name=expr(n.func)
        if name=='len':return '('+args+').length'
        if name=='str':return 'String('+args+')'
        return name+'('+args+')'
    raise ValueError(ast.dump(n))

def block(stmts,nest=0):
    out=[];pad='  '*nest
    for s in stmts:
        if isinstance(s,ast.FunctionDef):
            args=[p.arg for p in s.args.args]
            local=sorted({a.id for a in ast.walk(s) if isinstance(a,ast.Name) and isinstance(a.ctx,ast.Store)}-set(args))
            out.append(pad+'function '+s.name+'('+','.join(args)+'){')
            if local:out.append(pad+'  let '+','.join(local)+';')
            out+=block(s.body,nest+1)+[pad+'}']
        elif isinstance(s,ast.Assign):
            out.append(pad+('const ' if nest==0 else '')+expr(s.targets[0])+' = '+expr(s.value)+';')
        elif isinstance(s,ast.AugAssign):out.append(pad+expr(s.target)+OPS[type(s.op)]+'='+expr(s.value)+';')
        elif isinstance(s,ast.For):
            v=expr(s.target);it=s.iter
            if isinstance(it,ast.Call) and it.func.id=='range':head=f'{v}=0; {v}<{expr(it.args[0])}; {v}++'
            else:head=v+' of '+expr(it)
            out+=[pad+'for ('+head+'){']+block(s.body,nest+1)+[pad+'}']
        elif isinstance(s,ast.If):
            out+=[pad+'if '+ '('+expr(s.test)+'){']+block(s.body,nest+1)+[pad+'}']
            if s.orelse:out+=[pad+'else {']+block(s.orelse,nest+1)+[pad+'}']
        elif isinstance(s,ast.Expr):out.append(pad+expr(s.value)+';')
        elif isinstance(s,ast.Break):out.append(pad+'break;')
        elif isinstance(s,ast.Return):out.append(pad+'return '+(expr(s.value) if s.value else '')+';')
        else:raise ValueError(ast.dump(s))
    return out
def compile_rules(source):
    return '\n'.join(block(ast.parse(source).body))
