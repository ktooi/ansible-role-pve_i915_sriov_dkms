import unittest

from ansible.errors import AnsibleFilterError

from filter_plugins.kernel_cmdline import boot_line


class KernelCommandLineTests(unittest.TestCase):
    grub = r"^[ \t]*(?:export[ \t]+)?GRUB_CMDLINE_LINUX_DEFAULT="
    systemd = r"^(?![ \t]*#)[ \t]*\S"
    params = [{"name": "quiet"}, {"name": "i915.max_vfs", "value": 3}]

    def test_grub_preserves_quoted_values_and_comments(self):
        original = r'GRUB_CMDLINE_LINUX_DEFAULT="root=LABEL=pve log=\"keep  quiet\" i915.max_vfs=7" # host'
        expected = r'GRUB_CMDLINE_LINUX_DEFAULT="root=LABEL=pve log=\"keep  quiet\" i915.max_vfs=3 quiet" # host'
        self.assertEqual(boot_line(original, "grub", self.grub, self.params), expected)
        self.assertEqual(boot_line(expected, "grub", self.grub, self.params), expected)

    def test_adds_or_expands_grub_assignment(self):
        expected = 'GRUB_CMDLINE_LINUX_DEFAULT="quiet i915.max_vfs=3"'
        for original in (
            "GRUB_TIMEOUT=5",
            'GRUB_CMDLINE_LINUX_DEFAULT=""',
            "GRUB_CMDLINE_LINUX_DEFAULT=quiet",
        ):
            with self.subTest(original=original):
                self.assertEqual(
                    boot_line(original, "grub", self.grub, self.params), expected
                )

    def test_systemd_preserves_root_and_updates_existing_argument(self):
        original = "# host\nroot=ZFS=rpool/ROOT/pve-1 boot=zfs i915.max_vfs=7 console=tty0 console=ttyS0\n"
        expected = "root=ZFS=rpool/ROOT/pve-1 boot=zfs i915.max_vfs=3 console=tty0 console=ttyS0 quiet"
        self.assertEqual(
            boot_line(original, "systemd-boot", self.systemd, self.params), expected
        )
        self.assertEqual(
            boot_line(expected, "systemd-boot", self.systemd, self.params), expected
        )

    def test_systemd_requires_an_existing_unambiguous_command_line(self):
        for original in ("# empty\n", "root=first\nroot=second\n"):
            with self.subTest(original=original), self.assertRaises(AnsibleFilterError):
                boot_line(original, "systemd-boot", self.systemd, self.params)
