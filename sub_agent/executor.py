from wasmtime import Store, Module, Instance, Engine, Linker, WasiConfig
import time

class WasmExecutor:
    def __init__(self):
        self.engine = Engine()
        self.linker = Linker(self.engine)
        self.linker.define_wasi()

    def run(self, wasm_content: bytes, function_name: str = "run", params: list = []):
        """
        Executes a WASM function safely.
        """
        store = Store(self.engine)
        
        # Configure WASI (Sandbox interactions)
        wasi = WasiConfig()
        wasi.inherit_stdout()
        wasi.inherit_stderr()
        store.set_wasi(wasi)

        try:
            # Compile and Instantiate
            module = Module(self.engine, wasm_content)
            instance = self.linker.instantiate(store, module)
            
            # Exported function
            func = instance.exports(store)[function_name]
            
            start_time = time.time()
            result = func(store, *params)
            duration = (time.time() - start_time) * 1000

            return {
                "status": "SUCCESS",
                "output": result,
                "duration_ms": duration
            }

        except Exception as e:
            return {
                "status": "FAILURE",
                "error": str(e)
            }
