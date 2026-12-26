extends Node
func _ready() -> void:
 var runner := Node.new()
 runner.set_script(load("res://tests/runner.gd"))
 get_tree().root.add_child.call_deferred(runner)
