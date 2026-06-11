import os
from SymbolTable import SymbolTable
from VMWriter import VMWriter
import re

class CompilationEngine:
    def __init__(self, tokens, input_file):
        abs_input = os.path.abspath(input_file)
        jack_dir = os.path.dirname(abs_input)
        project_root = os.path.dirname(jack_dir)
        output_dir = os.path.join(project_root, 'vm')
        os.makedirs(output_dir, exist_ok=True)
        filename = os.path.basename(input_file)

        parser_file = os.path.join(output_dir, filename.split('.')[0] + '.xml')
        self.parser = open(parser_file, 'w')

        vm_file = os.path.join(output_dir, filename.split('.')[0] + '.vm')
        self.vm_writer = VMWriter(vm_file)
        self.symbol_table = SymbolTable()
        self.indent = 0
        self.tokens = tokens
        self.token_index = 0

        self.if_label_count = 0
        self.while_label_count = 0

        self.keywords = {'class', 'constructor', 'function', 'method', 'field', 'static', 'var', 'int', 'char', 'boolean', 'void', 'true', 'false', 'null', 'this', 'let', 'do', 'if', 'else', 'while', 'return'}
        self.symbols = {'{', '}', '(', ')', '[', ']', '.', ',', ';', '+', '-', '*', '/', '&', '|', '<', '>', '=', '~'}

    def _write_tag(self, tag_name, is_closing=False):
        slash = '/' if is_closing else ''
        self.parser.write(f"{'  ' * self.indent}<{slash}{tag_name}>\n")

    def _token_type(self, token):
        if token in self.keywords:
            return 'KEYWORD'
        elif token in self.symbols:
            return 'SYMBOL'
        elif re.fullmatch(r'\d+', token):
            return 'INT_CONST'
        elif token.startswith('"') and token.endswith('"'):
            return 'STRING_CONST'
        else:
            return 'IDENTIFIER'
        
    def _peek(self):
        if self.token_index < len(self.tokens):
            return self.tokens[self.token_index][0]
        return None

    def _process_current_token(self):
        token = self._peek()
        ttype = self._token_type(token)
        if ttype == 'KEYWORD':
            tag, val = 'keyword', token
        elif ttype == 'SYMBOL':
            tag, val = 'symbol', token
            if val == '<': val = '&lt;'
            elif val == '>': val = '&gt;'
            elif val == '&': val = '&amp;'
            elif val == '"': val = '&quot;'
        elif ttype == 'IDENTIFIER':
            tag, val = 'identifier', token
        elif ttype == 'INT_CONST':
            tag, val = 'integerConstant', str(token)
        elif ttype == 'STRING_CONST':
            tag, val = 'stringConstant', token[1:-1]
        else:
            return

        self.parser.write(f"{'  ' * self.indent}<{tag}> {val} </{tag}>\n")
        self.token_index += 1

    def _consume(self, expected_type=None, expected_value=None, expected_values = None):
        if self.token_index >= len(self.tokens):
            raise SyntaxError("Unexpected end of token stream")

        token, line = self.tokens[self.token_index]
        ttype = self._token_type(token)

        if expected_value and token != expected_value:
            raise SyntaxError(f"Line {line}, Expected value '{expected_value}', got '{token}'")
        if expected_values and token not in expected_values:
            raise SyntaxError(f"Line {line}, Expected one of {expected_values}, got '{token}'")
        if expected_type and ttype != expected_type:
            raise SyntaxError(f"Line {line}, Expected type {expected_type}, got {ttype} ('{token}')")
        
        self._process_current_token()
        return token
    
    def _consume_type(self, allow_void=False):
        valid_primitives = {'int', 'char', 'boolean'}
        if allow_void:
            valid_primitives.add('void')

        token = self._peek()
        if token in valid_primitives:
            return self._consume(expected_values=valid_primitives)
        else:
            return self._consume(expected_type='IDENTIFIER')

    def _kind_to_segment(self, kind):
        if kind in ['static', 'field']:
            return 'this' if kind == 'field' else 'static'
        elif kind in ['arg', 'var']:
            return 'argument' if kind == 'arg' else 'local'
        return None

    def compileClass(self):
        self._write_tag('class')
        self.indent += 1
        
        self._consume(expected_type='KEYWORD', expected_value='class')
        self.class_name = self._consume(expected_type='IDENTIFIER')
        self._consume(expected_type='SYMBOL', expected_value='{')
        
        while self._peek() in ['static', 'field']:
            self.compileClassVarDec()
        
        while self._peek() in ['constructor', 'function', 'method']:
            self.compileSubroutine()

        self._consume(expected_type='SYMBOL', expected_value='}')

        self.indent -= 1   
        self.vm_writer.close() 
        self._write_tag('class', is_closing=True)
        self.parser.close()
    
    def compileClassVarDec(self):
        self._write_tag('classVarDec')
        self.indent += 1
        
        var_kind = self._consume(expected_type='KEYWORD', expected_values={'static', 'field'})
        var_type = self._consume_type()
        var_name = self._consume(expected_type='IDENTIFIER')

        self.symbol_table.define(var_name, var_type, var_kind)
        
        while self._peek() == ',':
            self._consume(expected_type='SYMBOL', expected_value=',')
            var_name = self._consume(expected_type='IDENTIFIER')
            self.symbol_table.define(var_name, var_type, var_kind)

        self._consume(expected_type='SYMBOL', expected_value=';')

        self.indent -= 1
        self._write_tag('classVarDec', is_closing=True)
    
    def compileSubroutine(self):
        self._write_tag('subroutineDec')
        self.indent += 1
        self.symbol_table.reset()
        
        subroutine_kind = self._consume(expected_type='KEYWORD', expected_values={'constructor', 'function', 'method'})
        _ = self._consume_type(allow_void=True)
        subroutine_name = self._consume(expected_type='IDENTIFIER')

        if subroutine_kind == 'method':
            self.symbol_table.define('this', self.class_name, 'arg')
        
        self._consume(expected_type='SYMBOL', expected_value='(')
        self.compileParameterList()
        self._consume(expected_type='SYMBOL', expected_value=')')

        self.compileSubroutineBody(subroutine_kind, subroutine_name)

        self.indent -= 1
        self._write_tag('subroutineDec', is_closing=True)

    def compileParameterList(self):
        self._write_tag('parameterList')
        self.indent += 1

        if self._peek() != ')':
            var_type = self._consume_type()
            var_name = self._consume(expected_type='IDENTIFIER')
            self.symbol_table.define(var_name, var_type, 'arg')
            
            while self._peek() == ',':
                self._consume(expected_type='SYMBOL', expected_value=',')
                var_type = self._consume_type()
                var_name = self._consume(expected_type='IDENTIFIER')
                self.symbol_table.define(var_name, var_type, 'arg')

        self.indent -= 1
        self._write_tag('parameterList', is_closing=True)

    def compileSubroutineBody(self, subroutine_kind, subroutine_name):
        self._write_tag('subroutineBody')
        self.indent += 1
        
        self._consume(expected_type='SYMBOL', expected_value='{')

        while self._peek() == 'var':
            self.compileVarDec()

        num_locals = self.symbol_table.varCount('var')
        self.vm_writer.writeFunction(f"{self.class_name}.{subroutine_name}", num_locals)

        if subroutine_kind == 'constructor':
            field_count = self.symbol_table.varCount('field')
            self.vm_writer.writePush('constant', field_count)
            self.vm_writer.writeCall('Memory.alloc', 1)
            self.vm_writer.writePop('pointer', 0)
        elif subroutine_kind == 'method':
            self.vm_writer.writePush('argument', 0)
            self.vm_writer.writePop('pointer', 0)

        self.compileStatements()
        self._consume(expected_type='SYMBOL', expected_value='}')

        self.indent -= 1
        self._write_tag('subroutineBody', is_closing=True)
    
    def compileVarDec(self):
        self._write_tag('varDec')
        self.indent += 1
        
        self._consume(expected_type='KEYWORD', expected_value='var')
        var_type = self._consume_type()
        var_name = self._consume(expected_type='IDENTIFIER')
        self.symbol_table.define(var_name, var_type, 'var')
        
        while self._peek() == ',':
            self._consume(expected_type='SYMBOL', expected_value=',')
            var_name = self._consume(expected_type='IDENTIFIER')
            self.symbol_table.define(var_name, var_type, 'var')

        self._consume(expected_type='SYMBOL', expected_value=';')
        
        self.indent -= 1
        self._write_tag('varDec', is_closing=True)

    def compileStatements(self):
        self._write_tag('statements')
        self.indent += 1
        
        while self._token_type(self._peek()) == 'KEYWORD':
            kw = self._peek()
            if kw == 'let': self.compileLet()
            elif kw == 'if': self.compileIf()
            elif kw == 'while': self.compileWhile()
            elif kw == 'do': self.compileDo()
            elif kw == 'return': self.compileReturn()
            else: break
            
        self.indent -= 1
        self._write_tag('statements', is_closing=True)
    
    def compileLet(self):
        self._write_tag('letStatement')
        self.indent += 1
        is_array = False

        self._consume(expected_type='KEYWORD', expected_value='let')
        var_name = self._consume(expected_type='IDENTIFIER')

        if self._peek() == '[':
            is_array = True
            self.vm_writer.writePush(self._kind_to_segment(self.symbol_table.kindOf(var_name)), self.symbol_table.indexOf(var_name))
            self._consume(expected_type='SYMBOL', expected_value='[')
            self.compileExpression()
            self._consume(expected_type='SYMBOL', expected_value=']')
            self.vm_writer.writeArithmetic('add')

        self._consume(expected_type='SYMBOL', expected_value='=')
        self.compileExpression()
        self._consume(expected_type='SYMBOL', expected_value=';')

        if is_array:
            self.vm_writer.writePop('temp', 0)
            self.vm_writer.writePop('pointer', 1)
            self.vm_writer.writePush('temp', 0)
            self.vm_writer.writePop('that', 0)
        else:
            self.vm_writer.writePop(self._kind_to_segment(self.symbol_table.kindOf(var_name)), self.symbol_table.indexOf(var_name))
        
        self.indent -= 1
        self._write_tag('letStatement', is_closing=True)

    def compileIf(self):
        self._write_tag('ifStatement')
        self.indent += 1

        l1 = f'IF_TRUE{self.if_label_count}'
        l2 = f'IF_FALSE{self.if_label_count}'
        l3 = f'IF_END{self.if_label_count}'
        self.if_label_count += 1

        self._consume(expected_type='KEYWORD', expected_value='if')
        self._consume(expected_type='SYMBOL', expected_value='(')
        self.compileExpression()
        self._consume(expected_type='SYMBOL', expected_value=')')

        self.vm_writer.writeIf(l1)
        self.vm_writer.writeGoto(l2)

        self.vm_writer.writeLabel(l1)
        self._consume(expected_type='SYMBOL', expected_value='{')
        self.compileStatements()
        self._consume(expected_type='SYMBOL', expected_value='}')

        if self._peek() == 'else':
            self.vm_writer.writeGoto(l3)
            self.vm_writer.writeLabel(l2)
            self._consume(expected_type='KEYWORD', expected_value='else')
            self._consume(expected_type='SYMBOL', expected_value='{')
            self.compileStatements()
            self._consume(expected_type='SYMBOL', expected_value='}')
            self.vm_writer.writeLabel(l3)
        else:
            self.vm_writer.writeLabel(l2)

        self.indent -= 1
        self._write_tag('ifStatement', is_closing=True)

    def compileWhile(self):
        self._write_tag('whileStatement')
        self.indent += 1

        l1 = f'WHILE_EXP{self.while_label_count}'
        l2 = f'WHILE_END{self.while_label_count}'
        self.while_label_count += 1

        self.vm_writer.writeLabel(l1)

        self._consume(expected_type='KEYWORD', expected_value='while')
        self._consume(expected_type='SYMBOL', expected_value='(')
        self.compileExpression()
        self._consume(expected_type='SYMBOL', expected_value=')')

        self.vm_writer.writeArithmetic('not')
        self.vm_writer.writeIf(l2)
        
        self._consume(expected_type='SYMBOL', expected_value='{')
        self.compileStatements()
        self._consume(expected_type='SYMBOL', expected_value='}')

        self.vm_writer.writeGoto(l1)
        self.vm_writer.writeLabel(l2)

        self.indent -= 1
        self._write_tag('whileStatement', is_closing=True)

    def compileDo(self):
        self._write_tag('doStatement')
        self.indent += 1

        self._consume(expected_type='KEYWORD', expected_value='do')

        name = self._consume(expected_type='IDENTIFIER')
        n_args = 0

        if self._peek() == '.':
            self._consume(expected_type='SYMBOL', expected_value='.')
            sub_name = self._consume(expected_type='IDENTIFIER')
            obj_type = self.symbol_table.typeOf(name)
            if obj_type:
                self.vm_writer.writePush(self._kind_to_segment(self.symbol_table.kindOf(name)), self.symbol_table.indexOf(name))
                full_name = f"{obj_type}.{sub_name}"
                n_args = 1
            else:
                full_name = f"{name}.{sub_name}"

        else:
            sub_name = name
            self.vm_writer.writePush('pointer', 0)
            full_name = f"{self.class_name}.{sub_name}"
            n_args = 1

        self._consume(expected_type='SYMBOL', expected_value='(')
        n_args += self.compileExpressionList()
        self._consume(expected_type='SYMBOL', expected_value=')')
        self.vm_writer.writeCall(full_name, n_args)
        
        self._consume(expected_type='SYMBOL', expected_value=';')
        self.vm_writer.writePop('temp', 0)
        self.indent -= 1
        self._write_tag('doStatement', is_closing=True)

    def compileReturn(self):
        self._write_tag('returnStatement')
        self.indent += 1

        self._consume(expected_type='KEYWORD', expected_value='return')
        if self._peek() != ';':
            self.compileExpression()
        else:
            self.vm_writer.writePush('constant', 0)
        self._consume(expected_type='SYMBOL', expected_value=';')

        self.indent -= 1
        self.vm_writer.writeReturn()
        self._write_tag('returnStatement', is_closing=True)

    def compileExpression(self):
        self._write_tag('expression')
        self.indent += 1
        self.compileTerm()

        while self._peek() in ['+', '-', '*', '/', '&', '|', '<', '>', '=']:
            op = self._consume(expected_type='SYMBOL', expected_values={'+', '-', '*', '/', '&', '|', '<', '>', '='})
            self.compileTerm()
            
            if op == '+': self.vm_writer.writeArithmetic('add')
            elif op == '-': self.vm_writer.writeArithmetic('sub')
            elif op == '*': self.vm_writer.writeCall('Math.multiply', 2)
            elif op == '/': self.vm_writer.writeCall('Math.divide', 2)
            elif op == '&': self.vm_writer.writeArithmetic('and')
            elif op == '|': self.vm_writer.writeArithmetic('or')
            elif op == '<': self.vm_writer.writeArithmetic('lt')
            elif op == '>': self.vm_writer.writeArithmetic('gt')
            elif op == '=': self.vm_writer.writeArithmetic('eq')

        self.indent -= 1
        self._write_tag('expression', is_closing=True)

    def compileTerm(self):
        self._write_tag('term')
        self.indent += 1

        token = self._peek()
        ttype = self._token_type(token)

        if ttype == 'INT_CONST':
            val = self._consume(expected_type='INT_CONST')
            self.vm_writer.writePush('constant', val)

        elif ttype == 'STRING_CONST':
            val = self._consume(expected_type='STRING_CONST')
            s = val[1:-1]
            self.vm_writer.writePush('constant', len(s))
            self.vm_writer.writeCall('String.new', 1)
            for char in s:
                self.vm_writer.writePush('constant', ord(char))
                self.vm_writer.writeCall('String.appendChar', 2)
                
        elif ttype == 'KEYWORD' and token in {'true', 'false', 'null', 'this'}:
            kw = self._consume(expected_type='KEYWORD', expected_values={'true', 'false', 'null', 'this'})
            if kw == 'true':
                self.vm_writer.writePush('constant', 0)
                self.vm_writer.writeArithmetic('not')
            elif kw in ['false', 'null']:
                self.vm_writer.writePush('constant', 0)
            elif kw == 'this':
                self.vm_writer.writePush('pointer', 0)

        elif ttype == 'IDENTIFIER':
            var_name = self._consume(expected_type='IDENTIFIER')

            if self._peek() == '[':
                self.vm_writer.writePush(self._kind_to_segment(self.symbol_table.kindOf(var_name)), self.symbol_table.indexOf(var_name))
                self._consume(expected_type='SYMBOL', expected_value='[')
                self.compileExpression()
                self._consume(expected_type='SYMBOL', expected_value=']')
                self.vm_writer.writeArithmetic('add')
                self.vm_writer.writePop('pointer', 1)
                self.vm_writer.writePush('that', 0)

            elif self._peek() == '(':
                self.vm_writer.writePush('pointer', 0)
                self._consume(expected_type='SYMBOL', expected_value='(')
                n_args = self.compileExpressionList()
                self._consume(expected_type='SYMBOL', expected_value=')')
                self.vm_writer.writeCall(f"{self.class_name}.{var_name}", n_args + 1)
            
            elif self._peek() == '.':
                self._consume(expected_type='SYMBOL', expected_value='.')
                method_name = self._consume(expected_type='IDENTIFIER')
                n_args = 0
                obj_type = self.symbol_table.typeOf(var_name)

                if obj_type:
                    self.vm_writer.writePush(self._kind_to_segment(self.symbol_table.kindOf(var_name)), self.symbol_table.indexOf(var_name))
                    full_name = f"{obj_type}.{method_name}"
                    n_args = 1
                else:
                    full_name = f"{var_name}.{method_name}"
                
                self._consume(expected_type='SYMBOL', expected_value='(')
                n_args += self.compileExpressionList()
                self._consume(expected_type='SYMBOL', expected_value=')')
                self.vm_writer.writeCall(full_name, n_args)

            else:
                self.vm_writer.writePush(self._kind_to_segment(self.symbol_table.kindOf(var_name)), self.symbol_table.indexOf(var_name))

        elif ttype == 'SYMBOL':
            if token == '(':
                self._consume(expected_type='SYMBOL', expected_value='(')
                self.compileExpression()
                self._consume(expected_type='SYMBOL', expected_value=')')
            elif token in ['-', '~']:
                self._consume(expected_type='SYMBOL', expected_values={'-', '~'})
                self.compileTerm()
                self.vm_writer.writeArithmetic('neg' if token == '-' else 'not')

        self.indent -= 1
        self._write_tag('term', is_closing=True)

    def compileExpressionList(self):
        expression_count = 0
        self._write_tag('expressionList')
        self.indent += 1

        if self._peek() != ')':
            self.compileExpression()
            expression_count += 1
            while self._peek() == ',':
                self._consume(expected_type='SYMBOL', expected_value=',')
                self.compileExpression()
                expression_count += 1

        self.indent -= 1
        self._write_tag('expressionList', is_closing=True)
        return expression_count