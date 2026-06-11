import os
import argparse

class Parser:
    def __init__(self, file):
        self.file = file
        self.lines = []
        self.current_command = None
        self.instruction_type = None
        self.symbol = None
        self.dest = None
        self.comp = None
        self.jump = None

        with open(self.file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('//'):
                    self.lines.append(line.split('//')[0].strip())

    def has_more_commands(self):
        return len(self.lines) > 0

    def advance(self):
        if self.has_more_commands():
            self.dest = None
            self.comp = None
            self.jump = None
            self.symbol = None
            self.instruction_type = None
            self.current_command = self.lines.pop(0)
            if self.current_command.startswith('@'):
                self.instruction_type = 'A_COMMAND'
                self.symbol = self.current_command[1:]
            elif self.current_command.startswith('(') and self.current_command.endswith(')'):
                self.instruction_type = 'L_COMMAND'
                self.symbol = self.current_command[1:-1]
            else:
                self.instruction_type = 'C_COMMAND'
                if '=' in self.current_command:
                    parts = self.current_command.split('=')
                    self.dest = parts[0]
                    comp_jump = parts[1]
                else:
                    comp_jump = self.current_command
                if ';' in comp_jump:
                    parts = comp_jump.split(';')
                    self.comp = parts[0]
                    self.jump = parts[1]
                else:
                    self.comp = comp_jump

class Code:
    def dest(self, mnemonic):
        dest_table = {
            None: '000',
            'M': '001',
            'D': '010',
            'MD': '011',
            'A': '100',
            'AM': '101',
            'AD': '110',
            'AMD': '111'
        }
        return dest_table.get(mnemonic, '000')

    def comp(self, mnemonic):
        comp_table = {
            '0': '0101010',
            '1': '0111111',
            '-1': '0111010',
            'D': '0001100',
            'A': '0110000',
            '!D': '0001101',
            '!A': '0110001',
            '-D': '0001111',
            '-A': '0110011',
            'D+1': '0011111',
            'A+1': '0110111',
            'D-1': '0001110',
            'A-1': '0110010',
            'D+A': '0000010',           
            'D-A': '0010011',
            'A-D': '0000111',
            'D&A': '0000000',
            'D|A': '0010101',
            'M': '1110000',
            '!M': '1110001',
            '-M': '1110011',
            'M+1': '1110111',
            'M-1': '1110010',
            'D+M': '1000010',
            'D-M': '1010011',
            'M-D': '1000111',
            'D&M': '1000000',
            'D|M': '1010101'
        }
        return comp_table.get(mnemonic, None)

    def jump(self, mnemonic):
        jump_table = {
            None: '000',
            'JGT': '001',
            'JEQ': '010',
            'JGE': '011',
            'JLT': '100',
            'JNE': '101',
            'JLE': '110',
            'JMP': '111'
        }
        return jump_table.get(mnemonic, None)
    
class SymbolTable:
    def __init__(self):
        self.table = {
            'R0': 0,
            'R1': 1,
            'R2': 2,
            'R3': 3,
            'R4': 4,
            'R5': 5,
            'R6': 6,
            'R7': 7,
            'R8': 8,
            'R9': 9,
            'R10': 10,
            'R11': 11,
            'R12': 12,
            'R13': 13,
            'R14': 14,
            'R15': 15
        }
        self.next_variable_address = 16

    def add_entry(self, symbol, address):
        self.table[symbol] = address

    def contains(self, symbol):
        return symbol in self.table

    def get_address(self, symbol):
        return self.table.get(symbol, None)
    
    def add_variable(self, symbol):
        if not self.contains(symbol):
            self.add_entry(symbol, self.next_variable_address)
            self.next_variable_address += 1
        

def assemble(input_file, output_file):
    parser = Parser(input_file)
    code = Code()
    symbol_table = SymbolTable()

    rom_address = 0
    pass1_lines = list(parser.lines)
    
    for line in pass1_lines:
        if line.startswith('(') and line.endswith(')'):
            symbol = line[1:-1]
            symbol_table.add_entry(symbol, rom_address)
            parser.lines.remove(line) 
        else:
            rom_address += 1

    with open(output_file, 'w') as output_f:
        while parser.has_more_commands():
            parser.advance()
            if parser.instruction_type == 'A_COMMAND':
                symbol = parser.symbol
                if not symbol.isdigit():
                    if not symbol_table.contains(symbol):
                        symbol_table.add_variable(symbol)
                    address = symbol_table.get_address(symbol)
                else:
                    address = int(symbol)
                output_f.write(f'0{address:015b}\n')
            elif parser.instruction_type == 'C_COMMAND':
                comp_bits = code.comp(parser.comp)
                dest_bits = code.dest(parser.dest)
                jump_bits = code.jump(parser.jump)
                output_f.write(f'111{comp_bits}{dest_bits}{jump_bits}\n')

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Assembler")
    parser.add_argument("input", help="Path to a .asm file or a directory containing .asm files")
    parser.add_argument("--output", default="hack", help="Output directory for .hack files (default: hack)")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.output):
        os.makedirs(args.output)

    if os.path.isfile(args.input):
        if args.input.endswith('.asm'):
            filename = os.path.basename(args.input)
            output_file = os.path.join(args.output, filename.replace('.asm', '.hack'))
            assemble(args.input, output_file)
            print(f"Assembled {filename} to {output_file}")
        else:
            print("Error: Input file must have .asm extension")
    elif os.path.isdir(args.input):
        for filename in os.listdir(args.input):
            if filename.endswith('.asm'):
                input_file = os.path.join(args.input, filename)
                output_file = os.path.join(args.output, filename.replace('.asm', '.hack'))
                assemble(input_file, output_file)
                print(f"Assembled {filename} to {output_file}")
    else:
        print(f"Error: Path {args.input} not found")
