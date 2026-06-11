import os
import argparse
from JackTokenizer import JackTokenizer
from CompilationEngine import CompilationEngine

def compile_jack_file(input_file, output_dir):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    filename = os.path.basename(input_file)
    output_file = os.path.join(output_dir, filename.replace('.jack', '.vm'))
    
    tokenizer = JackTokenizer(input_file)
    tokens = tokenizer.tokenize()
    engine = CompilationEngine(tokens, tokenizer.input_file)
    
    print(f"Compiling {filename}...")
    engine.compileClass()
    print(f"Finished compiling {filename}. Output written to {output_file}.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Jack Compiler")
    parser.add_argument("input", help="Path to a .jack file or a directory containing .jack files")
    parser.add_argument("--output", default="vm", help="Output directory for .vm files (default: vm)")
    
    args = parser.parse_args()
    
    if os.path.isfile(args.input):
        if args.input.endswith('.jack'):
            compile_jack_file(args.input, args.output)
        else:
            print("Error: Input file must have .jack extension")
    elif os.path.isdir(args.input):
        for filename in os.listdir(args.input):
            if filename.endswith('.jack'):
                input_file = os.path.join(args.input, filename)
                compile_jack_file(input_file, args.output)
    else:
        print(f"Error: Path {args.input} not found")
