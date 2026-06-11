# Jack-to-Hack Translator

This project translates Jack source code into Hack machine code.

## Translation Pipeline

The translation process consists of three main steps:

### 1. Jack Compiler
Translates `.jack` source files into VM (Virtual Machine) files.
```bash
python src/JackCompiler.py jack/ --output vm
```
- **Input:** `.jack` files in the `jack/` directory.
- **Output:** `.vm` files in the `vm/` directory.

### 2. VM Translator
Translates `.vm` files into Hack assembly files.
```bash
python src/VMTranslator.py vm/ --output asm
```
- **Input:** `.vm` files in the `vm/` directory.
- **Output:** `.asm` files in the `asm/` directory.

### 3. Assembler
Translates `.asm` files into Hack binary files.
```bash
python src/Assembler.py asm/ --output hack
```
- **Input:** `.asm` files in the `asm/` directory.
- **Output:** `.hack` files in the `hack/` directory.

## Usage Summary
To translate the entire project from Jack to Hack:
```bash
python src/JackCompiler.py jack/ --output vm && python src/VMTranslator.py vm/ --output asm && python src/Assembler.py asm/ --output hack
```
