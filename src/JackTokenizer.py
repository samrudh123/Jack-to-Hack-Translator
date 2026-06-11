import re
import os

class JackTokenizer:
    def __init__(self, input_file):
        self.keywords = r'\b(class|constructor|function|method|field|static|var|int|char|boolean|void|true|false|null|this|let|do|if|else|while|return)\b'
        self.symbols = r'[\{\}\(\)\[\]\.\,\;\+\-\*\/\&\|\<\>\=\~]'
        self.integer_constant = r'\d+'
        self.string_constant = r'"[^"]*"'
        self.identifiers = r'[A-Za-z_][A-Za-z0-9_]*'
        
        self.other_patterns = re.compile(f'({self.keywords})|({self.symbols})|({self.integer_constant})|({self.identifiers})')
        
        self.input_file = input_file
        self.tokens = []
        with open(self.input_file, 'r') as f:
            content = f.read()

        state = "DEFAULT"
        temp_str = ""
        current_line = 1
        i = 0
        while i < len(content):
            char = content[i]
            next_char = content[i+1] if i + 1 < len(content) else ''

            if char == '\n':
                current_line += 1

            if state == "DEFAULT":
                if char == '"':
                    state = "STRING_CONST"
                    temp_str += char
                elif char == '/' and next_char == '/':
                    state = "LINE_COMMENT"
                    i += 1
                elif char == '/' and next_char == '*':
                    state = "BLOCK_COMMENT"
                    i += 1
                elif not char.isspace():
                    match = self.other_patterns.match(content, i)
                    if match:
                        token_text = match.group(0)
                        self.tokens.append((token_text, current_line))
                        i += len(match.group(0)) - 1
            
            elif state == "STRING_CONST":
                temp_str += char
                if char == '"':
                    self.tokens.append((temp_str, current_line))
                    temp_str = ""
                    state = "DEFAULT"
            
            elif state == "LINE_COMMENT":
                if char == '\n':
                    state = "DEFAULT"
            
            elif state == "BLOCK_COMMENT":
                if char == '*' and next_char == '/':
                    state = "DEFAULT"
                    i += 1
            
            i += 1

        self.current_token_index = -1
        self.current_token = None

    def has_more_tokens(self):
        return self.current_token_index < len(self.tokens) - 1
    
    def advance(self):
        if self.has_more_tokens():
            self.current_token_index += 1
            self.current_token = self.tokens[self.current_token_index]
        else:
            self.current_token = None
        
    def token_type(self):
        if not self.current_token: return None
        token_str = self.current_token[0]
        if re.fullmatch(self.keywords, token_str): return 'KEYWORD'
        if re.fullmatch(self.symbols, token_str): return 'SYMBOL'
        if re.fullmatch(self.integer_constant, token_str): return 'INT_CONST'
        if re.fullmatch(self.string_constant, token_str): return 'STRING_CONST'
        if re.fullmatch(self.identifiers, token_str): return 'IDENTIFIER'
        
    def keyword(self):
        if self.token_type() == 'KEYWORD':
            return self.current_token[0]
        raise ValueError(f"'{self.current_token[0]}' is not a keyword")
    
    def symbol(self):
        if self.token_type() == 'SYMBOL':
            sym = self.current_token[0]
            if sym == '<': return '&lt;'
            if sym == '>': return '&gt;'
            if sym == '&': return '&amp;'
            if sym == '"': return '&quot;'
            return sym
        raise ValueError(f"'{self.current_token[0]}' is not a symbol")

    def identifier(self):
        if self.token_type() == 'IDENTIFIER':
            return self.current_token[0]
        raise ValueError(f"'{self.current_token[0]}' is not an identifier")
        
    def int_val(self):
        if self.token_type() == 'INT_CONST':
            return int(self.current_token[0])
        raise ValueError(f"'{self.current_token[0]}' is not an integer constant")
    
    def string_val(self):
        if self.token_type() == 'STRING_CONST':
            return self.current_token[0][1:-1]
        raise ValueError(f"'{self.current_token[0]}' is not a string constant")

    def tokenize(self):
        abs_input = os.path.abspath(self.input_file)
        jack_dir = os.path.dirname(abs_input)
        project_root = os.path.dirname(jack_dir)
        output_dir = os.path.join(project_root, 'vm')
        os.makedirs(output_dir, exist_ok=True)
        filename = os.path.basename(self.input_file)
        output_file = os.path.join(output_dir, filename.split('.')[0] + 'T.xml')
        with open(output_file, 'w') as f:
            f.write('<tokens>\n')
            while self.has_more_tokens():
                self.advance()
                ttype = self.token_type()
                if ttype == 'KEYWORD':
                    f.write(f"  <keyword> {self.keyword()} </keyword>\n")
                elif ttype == 'SYMBOL':
                    f.write(f"  <symbol> {self.symbol()} </symbol>\n")
                elif ttype == 'IDENTIFIER':
                    f.write(f"  <identifier> {self.identifier()} </identifier>\n")
                elif ttype == 'INT_CONST':
                    f.write(f"  <integerConstant> {self.int_val()} </integerConstant>\n")
                elif ttype == 'STRING_CONST':
                    f.write(f"  <stringConstant> {self.string_val()} </stringConstant>\n")
            f.write('</tokens>\n')
            f.close()
        
        return self.tokens