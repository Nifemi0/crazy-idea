(module
  (func $compute_dw (param $x f32) (param $y f32) (param $w f32) (param $b f32) (result f32)
    ;; Calculate prediction: y_pred = x * w + b
    local.get $x
    local.get $w
    f32.mul
    local.get $b
    f32.add
    ;; Calculate error: diff = y_pred - y
    local.get $y
    f32.sub
    ;; Calculate partial derivative w.r.t w: dw = 2 * diff * x
    local.get $x
    f32.mul
    f32.const 2.0
    f32.mul
  )
  (func $compute_db (param $x f32) (param $y f32) (param $w f32) (param $b f32) (result f32)
    ;; Calculate prediction: y_pred = x * w + b
    local.get $x
    local.get $w
    f32.mul
    local.get $b
    f32.add
    ;; Calculate error: diff = y_pred - y
    local.get $y
    f32.sub
    ;; Calculate partial derivative w.r.t b: db = 2 * diff
    f32.const 2.0
    f32.mul
  )
  (export "compute_dw" (func $compute_dw))
  (export "compute_db" (func $compute_db))
)
