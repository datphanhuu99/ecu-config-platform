from textual.screen import Screen
from textual.widgets import Select, Button, Label, Header, Footer, Input, ListView, ListItem, Static
from textual.containers import Vertical, Horizontal, ScrollableContainer
from protocol.type_registry import FIELD_TYPES
import os
import yaml

class CommandManagerScreen(Screen):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.commands_list = []  # List of all command definitions (both TX and RX)
        self.selected_cmd = None
        self.is_editing = False
        self.field_counter = 0

    def compose(self):
        yield Header()
        with Horizontal():
            # Left panel - List of Commands
            with Vertical(id="left_panel"):
                yield Label("[bold]Commands List[/bold]")
                with Horizontal(id="filter_area"):
                    yield Label("Filter: ")
                    yield Select([("All", "all"), ("TX (Commands)", "tx"), ("RX (Messages)", "rx")], value="all", id="filter_select")
                yield ListView(id="cmd_list")
                yield Button("Add New Command", variant="success", id="add_btn")
            
            # Right panel - View Details / Edit Form
            with Vertical(id="right_panel"):
                yield ScrollableContainer(id="details_container")
        yield Footer()

    async def on_mount(self):
        # Style layout
        left_panel = self.query_one("#left_panel")
        left_panel.styles.width = "28%"
        left_panel.styles.border_right = ("solid", "gray")
        left_panel.styles.padding = 1
        
        right_panel = self.query_one("#right_panel")
        right_panel.styles.width = "72%"
        right_panel.styles.padding = 1
        
        filter_area = self.query_one("#filter_area")
        filter_area.styles.height = "auto"
        filter_area.styles.align = ("left", "middle")
        filter_area.styles.margin = (0, 0, 1, 0)
        
        self.load_commands()
        await self.show_welcome_message()

    def load_commands(self):
        # Combine TX and RX commands from format_loader
        self.commands_list = []
        
        # TX
        for name, cmd in self.app.controller.format_loader.commands.items():
            cmd_copy = dict(cmd)
            cmd_copy['direction'] = 'tx'
            self.commands_list.append(cmd_copy)
            
        # RX
        for variants in self.app.controller.format_loader.rx_message_variants.values():
            for rx in variants:
                rx_copy = dict(rx)
                rx_copy['direction'] = 'rx'
                self.commands_list.append(rx_copy)
            
        # Sort by direction then name
        self.commands_list.sort(key=lambda x: (x['direction'], x['name']))
        self.refresh_list()

    def refresh_list(self):
        filter_val = self.query_one("#filter_select").value
        list_view = self.query_one("#cmd_list")
        list_view.clear()
        
        self.filtered_cmds = []
        for cmd in self.commands_list:
            if filter_val == "all" or cmd['direction'] == filter_val:
                self.filtered_cmds.append(cmd)
                variant = ""
                if cmd['direction'] == "rx" and "payload_len" in cmd:
                    variant = f" len:{cmd['payload_len']}"
                label = f"{cmd['name']} (ID: 0x{cmd['msg_id']:02X}{variant}) [{cmd['direction'].upper()}]"
                list_view.append(ListItem(Label(label)))

    async def on_select_changed(self, event: Select.Changed):
        if event.select.id == "filter_select":
            self.refresh_list()
            await self.show_welcome_message()

    async def on_list_view_selected(self, event: ListView.Selected):
        if self.is_editing:
            self.app.notify("Please save or cancel editing current command first.", severity="warning")
            return
            
        idx = event.list_view.index
        if idx is not None and 0 <= idx < len(self.filtered_cmds):
            self.selected_cmd = self.filtered_cmds[idx]
            await self.show_details()

    async def show_welcome_message(self):
        self.selected_cmd = None
        container = self.query_one("#details_container")
        await container.query("*").remove()
        await container.mount(Static("[bold cyan]ECU Command Manager[/bold cyan]\n\n"
                                     "Select a command from the list to view, edit, or delete it.\n"
                                     "Click 'Add New Command' to create a new command template.", id="welcome_msg"))

    async def show_details(self):
        if not self.selected_cmd:
            return
        container = self.query_one("#details_container")
        await container.query("*").remove()
        
        cmd = self.selected_cmd
        
        # Build child widgets for details view
        widgets_to_mount = [
            Label(f"[bold cyan]Command Details[/bold cyan]\n", classes="section-title"),
            Label(f"[bold]Name:[/bold] {cmd['name']}"),
            Label(f"[bold]Message ID:[/bold] 0x{cmd['msg_id']:02X} ({cmd['msg_id']})"),
            Label(f"[bold]Direction:[/bold] {cmd['direction'].upper()}"),
            Label("\n[bold]Payload Fields:[/bold]")
        ]
        
        fields = cmd.get('payload', [])
        if not fields:
            widgets_to_mount.append(Label("  No payload fields (0 bytes)"))
        else:
            for field in fields:
                field_str = f"  • {field['name']}: {field['type']} ({field.get('endian', 'little')} endian)"
                if 'enum' in field:
                    field_str += f" | Enum: {field['enum']}"
                if 'map' in field:
                    field_str += f" | Map: {field['map']}"
                if 'default' in field:
                    field_str += f" | Default: {field['default']}"
                widgets_to_mount.append(Label(field_str))
                if 'description' in field and field['description']:
                    widgets_to_mount.append(Label(f"    └ Hint: {field['description']}", classes="field-detail-desc"))
                
        # Buttons area
        btn_area = Horizontal(
            Button("Edit Command", variant="primary", id="edit_cmd_btn"),
            Button("Delete Command", variant="error", id="delete_cmd_btn"),
            id="details_btn_area"
        )
        btn_area.styles.height = "auto"
        btn_area.styles.margin = (2, 0, 0, 0)
        
        widgets_to_mount.append(btn_area)
        
        # Instantiate details with its children
        details = Vertical(*widgets_to_mount, id="details_view")
        await container.mount(details)

    async def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "add_btn":
            if self.is_editing:
                self.app.notify("Save or cancel current edits first.", severity="warning")
                return
            await self.show_edit_form(is_new=True)
        elif event.button.id == "edit_cmd_btn":
            await self.show_edit_form(is_new=False)
        elif event.button.id == "delete_cmd_btn":
            await self.delete_selected()
        elif event.button.id == "add_field_btn":
            await self.add_field_row()
        elif event.button.id == "save_form_btn":
            await self.save_form()
        elif event.button.id == "cancel_form_btn":
            await self.cancel_form()
        elif event.button.id.startswith("del_field_"):
            field_idx = event.button.id.replace("del_field_", "")
            await self.query_one(f"#field_row_{field_idx}").remove()

    async def show_edit_form(self, is_new=True):
        if not is_new and not self.selected_cmd:
            self.app.notify("No command selected to edit", severity="error")
            return
        if not is_new and self._has_array_field(self.selected_cmd):
            self.app.notify(
                "Array payload editing needs a dedicated editor. This RX schema is view-only for now.",
                severity="warning",
            )
            return
        self.is_editing = True
        container = self.query_one("#details_container")
        await container.query("*").remove()
        
        title = "Add New Command" if is_new else f"Edit Command: {self.selected_cmd['name']}"
        initial_name = "" if is_new else self.selected_cmd['name']
        initial_id = "" if is_new else f"0x{self.selected_cmd['msg_id']:02X}"
        initial_dir = "tx" if is_new else self.selected_cmd['direction']
        
        # Build field rows before mounting
        field_rows = []
        self.field_counter = 0
        if not is_new:
            for field in self.selected_cmd.get('payload', []):
                row = self.create_field_row(field)
                field_rows.append(row)
        else:
            row = self.create_field_row()
            field_rows.append(row)
            
        fields_scroll = ScrollableContainer(*field_rows, id="form_fields_list")
        fields_scroll.styles.height = "1fr"
        fields_scroll.styles.border = ("solid", "gray")
        fields_scroll.styles.padding = 1
        
        # Form control buttons
        ctrl_area = Horizontal(
            Button("Save", variant="primary", id="save_form_btn"),
            Button("Cancel", variant="default", id="cancel_form_btn"),
            id="form_ctrl_area"
        )
        ctrl_area.styles.height = "auto"
        ctrl_area.styles.margin = (2, 0, 0, 0)
        
        # Build entire form tree
        form = Vertical(
            Label(f"[bold green]{title}[/bold green]\n"),
            Label("Command Name (e.g. MOTOR_STOP):"),
            Input(value=initial_name, placeholder="UPPER_CASE_NAME", id="form_name"),
            Label("\nMessage ID (integer or hex, e.g. 16 or 0x10):"),
            Input(value=initial_id, placeholder="e.g. 0x10", id="form_msg_id"),
            Label("\nDirection:"),
            Select([("TX (Command to ECU)", "tx"), ("RX (Response from ECU)", "rx")], value=initial_dir, id="form_dir"),
            Label("\n[bold]Payload Fields:[/bold]"),
            Label("Field row: name | type | endian | delete"),
            Label("Details row: description | bytes length | enum options | ★ default raw value"),
            fields_scroll,
            Button("Add Field", variant="default", id="add_field_btn"),
            ctrl_area,
            id="edit_form"
        )
        form.styles.height = "100%"
        
        await container.mount(form)

    def create_field_row(self, field_def=None):
        field_id = self.field_counter
        self.field_counter += 1
        
        # Field Name
        initial_name = field_def['name'] if field_def else f"param_{field_id}"
        field_name_input = Input(value=initial_name, placeholder="Field Name", classes="field-name-in")
        field_name_input.styles.width = "2fr"
        
        # Type Select
        type_options = [(type_name, type_name) for type_name in FIELD_TYPES if type_name != "array"]
        initial_type = field_def['type'] if field_def else "uint8"
        type_select = Select(type_options, value=initial_type, classes="field-type-sel", allow_blank=True)
        type_select.styles.width = "1fr"
        
        # Endian Select
        endian_options = [("Little Endian", "little"), ("Big Endian", "big")]
        initial_endian = field_def.get('endian', 'little') if field_def else 'little'
        endian_select = Select(endian_options, value=initial_endian, classes="field-endian-sel", allow_blank=True)
        endian_select.styles.width = "1fr"
        
        # Delete Button
        del_btn = Button("X", variant="error", id=f"del_field_{field_id}", classes="del-field-btn")
        del_btn.styles.width = "auto"
        
        # Description Input
        initial_desc = field_def.get('description', '') if field_def else ''
        desc_input = Input(value=initial_desc, placeholder="Description / Hint (optional)", classes="field-desc-in")
        desc_input.styles.width = "1fr"

        initial_len = ""
        if field_def and field_def.get("type") == "bytes":
            initial_len = str(field_def.get("length", ""))
        len_input = Input(value=initial_len, placeholder="Length for bytes", classes="field-len-in")
        len_input.styles.width = "1fr"

        initial_enum = ""
        if field_def and "enum" in field_def:
            initial_enum = self._format_enum(field_def["enum"])
        enum_input = Input(
            value=initial_enum,
            placeholder="Enum options: 0=ECU, 1=GET",
            classes="field-enum-in",
        )
        enum_input.styles.width = "4fr"

        initial_default = "" if field_def is None else str(field_def.get("default", ""))
        default_input = Input(
            value=initial_default,
            placeholder="★ Default raw value",
            classes="field-default-in",
        )
        default_input.styles.width = "1fr"
        
        attrs_row = Horizontal(
            field_name_input,
            type_select,
            endian_select,
            del_btn,
            classes="form-field-attrs"
        )
        attrs_row.styles.height = "auto"
        attrs_row.styles.align = ("left", "middle")
        
        desc_row = Horizontal(
            desc_input,
            len_input,
            enum_input,
            default_input,
            classes="form-field-desc-row"
        )
        desc_row.styles.height = "auto"
        desc_row.styles.align = ("left", "middle")
        desc_row.styles.margin = (0, 0, 1, 0)
        desc_row.styles.padding = (0, 0, 0, 2)
        
        block = Vertical(
            attrs_row,
            desc_row,
            id=f"field_row_{field_id}",
            classes="form-field-row"
        )
        block.styles.height = "auto"
        block.styles.margin = (0, 0, 1, 0)
        
        return block

    async def add_field_row(self, field_def=None):
        container = self.query_one("#form_fields_list")
        row = self.create_field_row(field_def)
        await container.mount(row)

    async def cancel_form(self):
        self.is_editing = False
        if self.selected_cmd:
            await self.show_details()
        else:
            await self.show_welcome_message()

    async def delete_selected(self):
        if not self.selected_cmd:
            return
            
        cmd = self.selected_cmd
        name = cmd['name']
        msg_id = cmd['msg_id']
        direction = cmd['direction']
        
        if direction == 'tx':
            if name in self.app.controller.format_loader.commands:
                del self.app.controller.format_loader.commands[name]
        else:
            self._remove_rx_variant(msg_id, name, cmd.get("payload_len"))
                
        # Save back to file
        self.app.controller.format_loader.save_all()
        self.app.notify(f"Deleted {name}")
        
        # Reload
        self.load_commands()
        await self.show_welcome_message()
        
        # Update config screen
        self.update_other_screens()

    async def save_form(self):
        name_input = self.query_one("#form_name").value.strip()
        msg_id_input = self.query_one("#form_msg_id").value.strip()
        direction = self.query_one("#form_dir").value
        
        if not name_input:
            self.app.notify("Command Name cannot be empty.", severity="error")
            return
        
        # Parse MSG ID
        try:
            if msg_id_input.lower().startswith("0x"):
                msg_id = int(msg_id_input, 16)
            else:
                msg_id = int(msg_id_input)
        except ValueError:
            self.app.notify("Invalid Message ID. Must be integer or hex (e.g. 0x10).", severity="error")
            return
            
        # Parse payload fields
        payload = []
        for row in self.query(".form-field-row"):
            f_name = row.query_one(".field-name-in").value.strip()
            f_type = row.query_one(".field-type-sel").value
            f_endian = row.query_one(".field-endian-sel").value
            f_desc = row.query_one(".field-desc-in").value.strip()
            f_len = row.query_one(".field-len-in").value.strip()
            f_enum = row.query_one(".field-enum-in").value.strip()
            f_default = row.query_one(".field-default-in").value.strip()
            
            if not f_name:
                continue
            if f_type not in FIELD_TYPES or f_type == "array":
                self.app.notify(f"Unsupported field type for {f_name}: {f_type}", severity="error")
                return
            if f_endian not in {"little", "big"}:
                self.app.notify(f"Unsupported endian for {f_name}: {f_endian}", severity="error")
                return
            if f_type == "bytes":
                try:
                    length = int(f_len, 0)
                except ValueError:
                    self.app.notify(f"Invalid bytes length for field {f_name}", severity="error")
                    return
                if length < 0:
                    self.app.notify(f"Bytes length for field {f_name} must be >= 0", severity="error")
                    return
                
            field_entry = {
                'name': f_name,
                'type': f_type,
                'endian': f_endian
            }
            if f_type == "bytes":
                field_entry["length"] = length
            if f_desc:
                field_entry['description'] = f_desc
            if f_enum:
                try:
                    field_entry["enum"] = self._parse_enum(f_enum)
                except ValueError as exc:
                    self.app.notify(f"Invalid enum for field {f_name}: {exc}", severity="error")
                    return
            if f_default:
                try:
                    field_entry["default"] = int(f_default, 0)
                except ValueError:
                    field_entry["default"] = f_default
            payload.append(field_entry)
            
        # If we are editing, delete the old one first in case name or ID changed
        if not self.selected_cmd:
            # Adding new
            pass
        else:
            old_name = self.selected_cmd['name']
            old_id = self.selected_cmd['msg_id']
            old_dir = self.selected_cmd['direction']
            
            if old_dir == 'tx':
                if old_name in self.app.controller.format_loader.commands:
                    del self.app.controller.format_loader.commands[old_name]
            else:
                self._remove_rx_variant(old_id, old_name, self.selected_cmd.get("payload_len"))
                    
        # Construct command definition
        new_def = {
            'name': name_input,
            'msg_id': msg_id,
            'direction': direction,
            'payload': payload
        }
        if direction == "rx" and self.selected_cmd and "payload_len" in self.selected_cmd:
            new_def["payload_len"] = self.selected_cmd["payload_len"]
        
        # Add to correct list
        if direction == 'tx':
            self.app.controller.format_loader.commands[name_input] = new_def
        else:
            variants = self.app.controller.format_loader.rx_message_variants.setdefault(msg_id, [])
            variants.append(new_def)
            self.app.controller.format_loader.rebuild_rx_messages()
            
        # Save back to file
        self.app.controller.format_loader.save_all()
        self.app.notify(f"Saved {name_input}")
        
        # Reset editing state
        self.is_editing = False
        
        # Reload
        self.load_commands()
        
        # Find new item and show details
        self.selected_cmd = new_def
        await self.show_details()
        
        # Update config screen
        self.update_other_screens()

    def update_other_screens(self):
        try:
            config_scr = self.app.get_screen("config")
            config_scr.update_commands()
        except Exception:
            pass

    def _has_array_field(self, cmd):
        return any(field.get("type") == "array" for field in cmd.get("payload", []))

    def _format_enum(self, enum_map):
        return ", ".join(f"{key}={value}" for key, value in enum_map.items())

    def _parse_enum(self, text):
        enum_map = {}
        chunks = text.replace("\n", ",").split(",")
        for chunk in chunks:
            item = chunk.strip()
            if not item:
                continue
            if "=" in item:
                raw_key, label = item.split("=", 1)
            elif ":" in item:
                raw_key, label = item.split(":", 1)
            else:
                raise ValueError(f"'{item}' must use raw=LABEL")

            raw_key = raw_key.strip()
            label = label.strip()
            if not raw_key or not label:
                raise ValueError(f"'{item}' must include both raw value and label")
            try:
                key = int(raw_key, 0)
            except ValueError as exc:
                raise ValueError(f"raw value '{raw_key}' is not an integer") from exc
            enum_map[key] = label

        if not enum_map:
            raise ValueError("enum is empty")
        return enum_map

    def _remove_rx_variant(self, msg_id, name, payload_len):
        variants = self.app.controller.format_loader.rx_message_variants.get(msg_id, [])
        remaining = [
            variant for variant in variants
            if not (
                variant.get("name") == name
                and variant.get("payload_len") == payload_len
            )
        ]
        if remaining:
            self.app.controller.format_loader.rx_message_variants[msg_id] = remaining
        else:
            self.app.controller.format_loader.rx_message_variants.pop(msg_id, None)
        self.app.controller.format_loader.rebuild_rx_messages()
        try:
            monitor_scr = self.app.get_screen("monitor")
            monitor_scr.update_commands()
        except Exception:
            pass
