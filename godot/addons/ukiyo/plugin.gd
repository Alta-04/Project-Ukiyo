@tool
extends EditorPlugin
# Enabling the plugin registers the "Ukiyo" autoload, so every script can use `Ukiyo.action_started.connect(...)`.

const AUTOLOAD_NAME := "Ukiyo"
const AUTOLOAD_PATH := "res://addons/ukiyo/ukiyo.gd"


func _enter_tree() -> void:
	add_autoload_singleton(AUTOLOAD_NAME, AUTOLOAD_PATH)


func _exit_tree() -> void:
	remove_autoload_singleton(AUTOLOAD_NAME)
