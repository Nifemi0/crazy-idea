from wasmtime import Engine, Module

def compile():
    print("[*] Compiling training.wat...")
    engine = Engine()
    
    with open("sub_agent/training.wat", "r") as f:
        wat_text = f.read()
        
    # Compile text to module
    module = Module(engine, wat_text)
    
    # Serialize to binary
    # Note: wasmtime-py's Module object might likely expose a way to get bytes 
    # or we can rely on engine.precompile_module(module) if available?
    # Let's try the standard approach for recent versions.
    try:
        wasm_bytes = module.serialize()
    except AttributeError:
        # Fallback for some versions? 
        print("[-] Error: Module.serialize() not found. Checking alternatives...")
        return
        
    with open("sub_agent/training.wasm", "wb") as f:
        f.write(wasm_bytes)
        
    print(f"[+] Success! Wrote {len(wasm_bytes)} bytes to sub_agent/training.wasm")

if __name__ == "__main__":
    compile()
