import os
import argparse

class Parser:
    def __init__(self, input_file):
        self.lines = []
        self.command = None

        with open(input_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('//'):
                    cleaned_line = line.split('//')[0].strip()
                self.lines.append(cleaned_line)

    def hasMoreLines(self):
        return len(self.lines) > 0
    
    def advance(self):
        if self.hasMoreLines():
            self.command = self.lines.pop(0)
        
    def commandType(self, command):
        if command.startswith('push'):
            return 'C_PUSH'
        elif command.startswith('pop'):
            return 'C_POP'
        elif command.startswith('label'):
            return 'C_LABEL'
        elif command.startswith('goto'):
            return 'C_GOTO'
        elif command.startswith('if-goto'):
            return 'C_IF'
        elif command.startswith('function'):
            return 'C_FUNCTION'
        elif command.startswith('call'):
            return 'C_CALL'
        elif command.startswith('return'):
            return 'C_RETURN'
        else:
            return 'C_ARITHMETIC'

    def arg1(self, command):
        if self.commandType(command) == 'C_ARITHMETIC':
            return command
        else:
            return command.split()[1]

    def arg2(self, command):
        if self.commandType(command) in ['C_PUSH', 'C_POP', 'C_FUNCTION', 'C_CALL']:
            return int(command.split()[2])
        else:
            return None

class CodeWriter:
    def __init__(self, output_file):
        self.output_file = output_file
        self.file = open(output_file, 'w')
        self.eq_label_count = 0
        self.lt_label_count = 0
        self.gt_label_count = 0
        self.return_label_count = 0
        self.current_file = None
        self.current_function = 'Sys.init'

        self.file.write('@256\n')
        self.file.write('D=A\n')
        self.file.write('@SP\n')
        self.file.write('M=D\n')

        self.file.write('@300\n')
        self.file.write('D=A\n')
        self.file.write('@LCL\n')
        self.file.write('M=D\n')

        self.file.write('@400\n')
        self.file.write('D=A\n')
        self.file.write('@ARG\n')
        self.file.write('M=D\n')

        self.file.write('@3000\n')
        self.file.write('D=A\n')
        self.file.write('@THIS\n')
        self.file.write('M=D\n')

        self.file.write('@3010\n')
        self.file.write('D=A\n')
        self.file.write('@THAT\n')
        self.file.write('M=D\n')

        self.writeCall('Sys.init', 0)
        self._write_global_return()
        self._write_global_call()

        self.file.write('@END\n')
        self.file.write('0;JMP\n')

    def _increment_sp(self):
        self.file.write('@SP\n')
        self.file.write('M=M+1\n')
    
    def _top(self):
        self.file.write('@SP\n')
        self.file.write('AM=M-1\n')
        self.file.write('D=M\n')

    def _compare(self):
        self.file.write('@SP\n')
        self.file.write('AM=M-1\n')
        self.file.write('D=M-D\n') 

    def _set_true(self):
        self.file.write('@SP\n')
        self.file.write('A=M\n')
        self.file.write('M=-1\n')

    def _set_false(self):
        self.file.write('@SP\n')
        self.file.write('A=M\n')
        self.file.write('M=0\n')

    def _write_global_return(self):
        self.file.write('(RETURN_STRAT)\n')
        self.file.write('@LCL\n')
        self.file.write('D=M\n')
        self.file.write('@R13\n')
        self.file.write('M=D\n')
        self.file.write('@5\n')
        self.file.write('A=D-A\n')
        self.file.write('D=M\n')
        self.file.write('@R14\n')
        self.file.write('M=D\n')
        self._top()
        self.file.write('@ARG\n')
        self.file.write('A=M\n')
        self.file.write('M=D\n')
        self.file.write('@ARG\n')
        self.file.write('D=M+1\n')
        self.file.write('@SP\n')
        self.file.write('M=D\n')
        for segment in ['THAT', 'THIS', 'ARG', 'LCL']:
            self.file.write('@R13\n')
            self.file.write('AM=M-1\n')
            self.file.write('D=M\n')
            self.file.write(f'@{segment}\n')
            self.file.write('M=D\n')
        self.file.write('@R14\n')
        self.file.write('A=M\n')
        self.file.write('0;JMP\n')

    def _write_global_call(self):
        self.file.write('(CALL_STRAT)\n')
        self.file.write('@R14\n')
        self.file.write('D=M\n')
        self.file.write('@SP\n')
        self.file.write('A=M\n')
        self.file.write('M=D\n')
        self._increment_sp()
        for segment in ['LCL', 'ARG', 'THIS', 'THAT']:
            self.file.write(f'@{segment}\n')
            self.file.write('D=M\n')
            self.file.write('@SP\n')
            self.file.write('A=M\n')
            self.file.write('M=D\n')
            self._increment_sp()
        
        self.file.write('@5\n')
        self.file.write('D=A\n')
        self.file.write('@R15\n')
        self.file.write('D=D+M\n')
        self.file.write('@SP\n')
        self.file.write('D=M-D\n')
        self.file.write('@ARG\n')
        self.file.write('M=D\n')
        self.file.write('@SP\n')
        self.file.write('D=M\n')
        self.file.write('@LCL\n')
        self.file.write('M=D\n')
        self.file.write('@R13\n')
        self.file.write('A=M\n')
        self.file.write('0;JMP\n')
    
    def setFileName(self, filename):
        self.current_file = filename

    def writeArithmetic(self, command):
        if command == 'add':
            self._top()
            self.file.write('@SP\n')
            self.file.write('AM=M-1\n')
            self.file.write('M=D+M\n')
            self._increment_sp()
        
        if command == 'sub':
            self._top()
            self.file.write('@SP\n')
            self.file.write('AM=M-1\n')
            self.file.write('M=M-D\n')
            self._increment_sp()

        if command == 'neg':
            self.file.write('@SP\n')
            self.file.write('AM=M-1\n')
            self.file.write('M=-M\n')
            self._increment_sp()
        
        if command == 'eq':
            self._top()
            self._compare()
            self.file.write(f'@EQ_TRUE_{self.eq_label_count}\n')
            self.file.write('D;JEQ\n')
            self._set_false()
            self.file.write(f'@END_EQ_{self.eq_label_count}\n')
            self.file.write('0;JMP\n')
            self.file.write(f'(EQ_TRUE_{self.eq_label_count})\n')
            self._set_true()
            self.file.write(f'@END_EQ_{self.eq_label_count}\n')
            self.file.write('0;JMP\n')
            self.file.write(f'(END_EQ_{self.eq_label_count})\n')
            self._increment_sp()
            self.eq_label_count += 1

        if command == 'gt':
            self._top()
            self._compare()
            self.file.write(f'@GT_TRUE_{self.gt_label_count}\n')
            self.file.write(f'D;JGT\n')
            self._set_false()
            self.file.write(f'@END_GT_{self.gt_label_count}\n')
            self.file.write('0;JMP\n')
            self.file.write(f'(GT_TRUE_{self.gt_label_count})\n')
            self._set_true()
            self.file.write(f'@END_GT_{self.gt_label_count}\n')
            self.file.write('0;JMP\n')
            self.file.write(f'(END_GT_{self.gt_label_count})\n')
            self._increment_sp()
            self.gt_label_count += 1
        
        if command == 'lt':
            self._top()
            self._compare()
            self.file.write(f'@LT_TRUE_{self.lt_label_count}\n')
            self.file.write(f'D;JLT\n')
            self._set_false()
            self.file.write(f'@END_LT_{self.lt_label_count}\n')
            self.file.write('0;JMP\n')
            self.file.write(f'(LT_TRUE_{self.lt_label_count})\n')
            self._set_true()
            self.file.write(f'@END_LT_{self.lt_label_count}\n')
            self.file.write('0;JMP\n')
            self.file.write(f'(END_LT_{self.lt_label_count})\n')
            self._increment_sp()
            self.lt_label_count += 1
        
        if command == 'and':
            self._top()
            self.file.write('@SP\n')
            self.file.write('AM=M-1\n')
            self.file.write('M=D&M\n')
            self._increment_sp()
        
        if command == 'or':
            self._top()
            self.file.write('@SP\n')
            self.file.write('AM=M-1\n')
            self.file.write('M=D|M\n')
            self._increment_sp()

        if command == 'not':
            self.file.write('@SP\n')
            self.file.write('AM=M-1\n')
            self.file.write('M=!M\n')
            self._increment_sp()

    def writePushPop(self, command_type, segment, index):
        if self.current_file:
            static_base = os.path.basename(self.current_file).replace('.vm', '')
        else:
            static_base = os.path.basename(self.output_file).replace('.asm', '')
        memory_segments = {'local': 'LCL', 'argument': 'ARG', 'this': 'THIS', 'that': 'THAT'}
        if command_type == 'C_PUSH':
            if segment == 'constant':
                self.file.write(f'@{index}\n')
                self.file.write('D=A\n')
                self.file.write('@SP\n')
                self.file.write('A=M\n')
                self.file.write('M=D\n')
                self._increment_sp()
            
            if segment in memory_segments:
                segment_pointer = memory_segments[segment]
                self.file.write(f'@{segment_pointer}\n')
                self.file.write('D=M\n')
                self.file.write(f'@{index}\n')
                self.file.write('A=D+A\n')
                self.file.write('D=M\n')
                self.file.write('@SP\n')
                self.file.write('A=M\n')
                self.file.write('M=D\n')
                self._increment_sp()

            if segment == 'temp':
                self.file.write(f'@5\n')
                self.file.write('D=A\n')
                self.file.write(f'@{index}\n')
                self.file.write('A=D+A\n')
                self.file.write('D=M\n')
                self.file.write('@SP\n')
                self.file.write('A=M\n')
                self.file.write('M=D\n')
                self._increment_sp()
            
            if segment == 'static':
                static_var = f'{static_base}.{index}'
                self.file.write(f'@{static_var}\n')
                self.file.write('D=M\n')
                self.file.write('@SP\n')
                self.file.write('A=M\n')
                self.file.write('M=D\n')
                self._increment_sp()
            
            if segment == 'pointer':
                pointer_addr = 3 if index == 0 else 4
                self.file.write(f'@{pointer_addr}\n')
                self.file.write('D=M\n')
                self.file.write('@SP\n')
                self.file.write('A=M\n')
                self.file.write('M=D\n')
                self._increment_sp()
        
        if command_type == 'C_POP':
            if segment in memory_segments:
                segment_pointer = memory_segments[segment]
                self.file.write(f'@{segment_pointer}\n')
                self.file.write('D=M\n')
                self.file.write(f'@{index}\n')
                self.file.write('D=D+A\n')
                self.file.write('@R13\n')
                self.file.write('M=D\n')
                self._top()
                self.file.write('@R13\n')
                self.file.write('A=M\n')
                self.file.write('M=D\n')
            
            if segment == 'temp':
                self.file.write(f'@5\n')
                self.file.write('D=A\n')
                self.file.write(f'@{index}\n')
                self.file.write('D=D+A\n')
                self.file.write('@R13\n')
                self.file.write('M=D\n')
                self._top()
                self.file.write('@R13\n')
                self.file.write('A=M\n')
                self.file.write('M=D\n')
            
            if segment == 'static':
                static_var = f'{static_base}.{index}'
                self._top()
                self.file.write(f'@{static_var}\n')
                self.file.write('M=D\n')
            
            if segment == 'pointer':
                pointer_addr = 3 if index == 0 else 4
                self._top()
                self.file.write(f'@{pointer_addr}\n')
                self.file.write('M=D\n')
        
    def writeLabel(self, label):
        self.file.write(f'({self.current_function}${label})\n')

    def writeGoto(self, label):
        self.file.write(f'@{self.current_function}${label}\n')
        self.file.write('0;JMP\n')
    
    def writeIf(self, label):
        self._top()
        self.file.write(f'@{self.current_function}${label}\n')
        self.file.write('D;JNE\n')
    
    def writeCall(self, function_name, num_args):
        return_label = f'{function_name}$return.{self.return_label_count}'
        self.return_label_count += 1
        self.file.write(f'@{return_label}\n')
        self.file.write('D=A\n')
        self.file.write('@R14\n')
        self.file.write('M=D\n')
        self.file.write(f'@{function_name}\n')
        self.file.write('D=A\n')
        self.file.write('@R13\n')
        self.file.write('M=D\n')
        self.file.write(f'@{num_args}\n')
        self.file.write('D=A\n')
        self.file.write('@R15\n')
        self.file.write('M=D\n')
        
        self.file.write('@CALL_STRAT\n')
        self.file.write('0;JMP\n')
        self.file.write(f'({return_label})\n')
    
    def writeFunction(self, function_name, num_locals):
        self.current_function = function_name
        self.file.write(f'({function_name})\n')
        for _ in range(num_locals):
            self.file.write('@SP\n')
            self.file.write('A=M\n')
            self.file.write('M=0\n')
            self._increment_sp()
    
    def writeReturn(self):
        self.file.write('@RETURN_STRAT\n')
        self.file.write('0;JMP\n')

    def close(self):
        self.file.write('(END)\n')
        self.file.close()

def translate(input_path, output_dir='asm'):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    if os.path.isfile(input_path) and input_path.endswith('.vm'):
        filename = os.path.basename(input_path)
        output_file = os.path.join(output_dir, filename.replace('.vm', 'Program.asm'))
        vm_files = [input_path]
    elif os.path.isdir(input_path):
        output_file = os.path.join(output_dir, 'Program.asm')
        vm_files = [os.path.join(input_path, f) for f in os.listdir(input_path) if f.endswith('.vm')]
    else:
        print(f"Error: Invalid input path {input_path}. Please provide a .vm file or a directory.")
        return

    code_writer = CodeWriter(output_file)

    for vm_file in vm_files:
        code_writer.setFileName(vm_file)
        parser = Parser(vm_file)

        while parser.hasMoreLines():
            parser.advance()
            command_type = parser.commandType(parser.command)
            if command_type == 'C_ARITHMETIC':
                code_writer.writeArithmetic(parser.arg1(parser.command))
            elif command_type in ['C_PUSH', 'C_POP']:
                code_writer.writePushPop(
                    command_type,
                    parser.arg1(parser.command),
                    parser.arg2(parser.command)
                    )
            elif command_type == 'C_LABEL':
                code_writer.writeLabel(parser.arg1(parser.command))
            elif command_type == 'C_GOTO':
                code_writer.writeGoto(parser.arg1(parser.command))
            elif command_type == 'C_IF':
                code_writer.writeIf(parser.arg1(parser.command))
            elif command_type == 'C_FUNCTION':
                code_writer.writeFunction(parser.arg1(parser.command), parser.arg2(parser.command))
            elif command_type == 'C_CALL':
                code_writer.writeCall(parser.arg1(parser.command), parser.arg2(parser.command))
                
            elif command_type == 'C_RETURN':
                code_writer.writeReturn()
    
    code_writer.close()
    print(f'Translation complete -> {os.path.basename(output_file)}')

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="VM Translator")
    parser.add_argument("input", help="Path to a .vm file or a directory containing .vm files")
    parser.add_argument("--output", default="asm", help="Output directory for .asm files (default: asm)")
    
    args = parser.parse_args()
    translate(args.input, args.output)
