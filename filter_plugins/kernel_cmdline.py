"""Merge kernel parameters without re-quoting unrelated boot options."""

import re

from ansible.errors import AnsibleFilterError

# Quoted values can contain spaces. GRUB's outer double quotes can also
# contain escaped double quotes around a kernel option value.
ARGUMENT = re.compile(r"""(?:\\".*?\\"|"(?:\\.|[^"\\])*"|'[^']*'|\\.|[^\s"'\\]+)+""")
GRUB_VALUE = re.compile(
    r"""(?P<quote>['"])(?P<args>.*?)(?P=quote)(?P<suffix>[ \t]*(?:#.*)?)"""
)
UNQUOTED_VALUE = re.compile(r"""(?P<args>[^ \t'"\\]*)(?P<suffix>[ \t]*(?:#.*)?)""")


def update_arguments(command_line, parameters):
    configured = {
        item["name"]: (
            f"{item['name']}={item['value']}" if "value" in item else item["name"]
        )
        for item in parameters
    }
    pending = configured.copy()

    def replace(match):
        token = match.group()
        name = token.partition("=")[0]
        if name in configured:
            return pending.pop(name, "")
        return token

    updated = ARGUMENT.sub(replace, command_line).strip()
    return " ".join(filter(None, [updated, *pending.values()]))


def boot_line(content, bootloader, line_pattern, parameters):
    # lineinfile edits the last match and appends a missing GRUB assignment.
    lines = [line for line in content.splitlines() if re.match(line_pattern, line)]
    if bootloader == "systemd-boot":
        if len(lines) != 1:
            raise AnsibleFilterError(
                "Expected one kernel command line in the systemd-boot cmdline file."
            )
        return update_arguments(lines[0], parameters)

    assignment = lines[-1] if lines else 'GRUB_CMDLINE_LINUX_DEFAULT=""'
    key, value = assignment.split("=", 1)
    match = GRUB_VALUE.fullmatch(value) or UNQUOTED_VALUE.fullmatch(value)
    if not match:
        raise AnsibleFilterError(
            "Expected a single-line GRUB_CMDLINE_LINUX_DEFAULT assignment."
        )
    quote = match.groupdict().get("quote", '"')
    args = update_arguments(match["args"], parameters)
    return f"{key}={quote}{args}{quote}{match['suffix']}"


class FilterModule:
    def filters(self):
        return {"pve_i915_sriov_dkms_boot_line": boot_line}
