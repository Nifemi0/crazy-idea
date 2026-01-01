// Configuration
const QUEEN_URL = "ws://localhost:8000/ws";
const WORKER_ID = "browser-" + Math.random().toString(36).substr(2, 8);

console.log(`[Background] Initializing Worker: ${WORKER_ID}`);

let socket = null;

function connect() {
    console.log(`[Socket] Connecting to ${QUEEN_URL}/${WORKER_ID}...`);
    socket = new WebSocket(`${QUEEN_URL}/${WORKER_ID}`);

    socket.onopen = () => {
        console.log("[Socket] Connected!");

        // Send Capabilities
        const heartbeat = {
            type: "HEARTBEAT",
            worker_id: WORKER_ID,
            status: "IDLE",
            capabilities: ["BROWSER_WASM", "JS_V8"],
            reputation_score: 10
        };
        socket.send(JSON.stringify(heartbeat));

        // Update Popup Status (via storage)
        chrome.storage.local.set({ status: "Connected", workerId: WORKER_ID });
    };

    socket.onmessage = async (event) => {
        try {
            const msg = JSON.parse(event.data);
            if (msg.type === "TASK_ASSIGNMENT") {
                await handleTask(msg.payload);
            }
        } catch (e) {
            console.error("Parse error:", e);
        }
    };

    socket.onclose = () => {
        console.warn("[Socket] Closed. Retrying in 5s...");
        chrome.storage.local.set({ status: "Disconnected" });
        setTimeout(connect, 5000);
    };

    socket.onerror = (err) => {
        console.error("[Socket] Error:", err);
        socket.close();
    };
}

// WASM Execution Logic
async function handleTask(task) {
    console.log(`[Task] Received ${task.task_id}: ${task.task_type}`);

    let resultStatus = "FAILURE";
    let output = null;
    let errorMsg = null;
    const startTime = performance.now();

    try {
        const wasmB64 = task.input_data.wasm_bytes;
        if (!wasmB64) throw new Error("No WASM bytes found");

        // Decode Base64 to ArrayBuffer
        const binaryString = atob(wasmB64);
        const bytes = new Uint8Array(binaryString.length);
        for (let i = 0; i < binaryString.length; i++) {
            bytes[i] = binaryString.charCodeAt(i);
        }

        // Instantiate WASM
        // We use a simple import object for WASI-like behavior (stubbed)
        const importObject = {
            env: {
                memory: new WebAssembly.Memory({ initial: 256, maximum: 256 })
            }
        };

        const { instance } = await WebAssembly.instantiate(bytes, importObject);

        // Run the function
        const funcName = task.input_data.function_name || "run";
        const params = task.input_data.params || [];

        if (typeof instance.exports[funcName] !== 'function') {
            throw new Error(`Function '${funcName}' not exported by WASM`);
        }

        // Execute!
        const result = instance.exports[funcName](...params);

        resultStatus = "SUCCESS";
        output = result;

    } catch (e) {
        console.error("[Task] Execution failed:", e);
        errorMsg = e.message;
    }

    const duration = performance.now() - startTime;
    console.log(`[Task] Result: ${resultStatus} (${output})`);

    // Send Result
    socket.send(JSON.stringify({
        type: "TASK_RESULT",
        payload: {
            task_id: task.task_id,
            worker_id: WORKER_ID,
            status: resultStatus,
            result_data: { output: output, error: errorMsg },
            telemetry: { duration_ms: duration }
        }
    }));
}

// Start
connect();
