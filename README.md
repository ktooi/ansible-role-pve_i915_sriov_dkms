# Ansible Role: pve_i915_sriov_dkms

This Ansible role manages the i915 SR-IOV DKMS module on Proxmox VE, ensuring the proper setup and configuration for enabling Intel GPU virtualization.

## Requirements

- An Intel GPU and platform that support SR-IOV, with virtualization enabled in firmware. [Intel graphics virtualization support](https://www.intel.com/content/www/us/en/support/articles/000093216/graphics/processor-graphics.html)
- Ansible facts gathered and ansible-core 2.15 or later. Use ansible-core 2.18 or later for a Debian 13 target running Python 3.13.
- A Proxmox VE host with the matching kernel headers available from its PVE repository.
- Linux 6.18.x through 7.3.x for the pinned release. Older kernels require a compatible upstream release and matching kernel bounds. [Upstream compatibility guide](https://github.com/strongtz/i915-sriov-dkms/blob/2026.11.26/README.md#required-kernel)

## Driver installation

Set `pve_i915_sriov_dkms_install_method` in the host or play variables.

| Method | How the role installs the driver |
|--------|----------------------------------|
| `git` (default) | Checks out the release tag, applies any configured DKMS patches and builds for the selected kernel. Use `pve_i915_sriov_dkms_git_version` to select a different revision. [Upstream manual installation](https://github.com/strongtz/i915-sriov-dkms/blob/2026.11.26/docs/install-manual.md) |
| `deb` | Downloads the upstream amd64 release package, verifies its SHA-256 and installs it through APT. The package registers the sources with DKMS. The role also checks that the selected kernel has the module. [Upstream Proxmox installation](https://github.com/strongtz/i915-sriov-dkms/blob/2026.11.26/docs/install-pve-host.md) |

Both methods default to release `2026.11.26`. When selecting another release for `deb`, also set `pve_i915_sriov_dkms_deb_checksum` to the SHA-256 published for that asset. Git builds support local patches through `pve_i915_sriov_dkms_patches`.

Git and the Debian package use the same `/usr/src/i915-sriov-dkms-<version>` directory and DKMS registration. To change methods **for the same release**, remove the old installation during a maintenance window. From Git, remove the registration with `dkms remove i915-sriov-dkms/<version> --all` and move the checkout out of the package's path, including any symlink to a custom checkout. From the package, use `apt remove i915-sriov-dkms`. Then rerun the role with the new method.

The role configures GRUB by default. For a Proxmox host using systemd-boot, select `pve_i915_sriov_dkms_bootloader: systemd-boot` to update `/etc/kernel/cmdline` and refresh its boot entries. Set `pve_i915_sriov_dkms_reboot: false` to schedule the required reboot yourself.

For Secure Boot hosts, enroll the DKMS signing key so the kernel can load the built modules. [Upstream Secure Boot guide](https://github.com/strongtz/i915-sriov-dkms/blob/2026.11.26/docs/secure-boot.md)

On Xe_LP hosts with older guest drivers or with Windows guests that require CCS, append `i915.xelp_enable_ccs=1` to the configured kernel parameters. [Upstream Xe_LP compatibility notes](https://github.com/strongtz/i915-sriov-dkms/blob/2026.11.26/README.md#-important-update-for-xe_lp-platforms-tgl--adl--rpl)

## Role Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `pve_i915_sriov_dkms_kern_ver` | `{{ ansible_facts['kernel'] }}` | Kernel version |
| `pve_i915_sriov_dkms_header_pkg` | `proxmox-headers-{{ pve_i915_sriov_dkms_kern_ver }}` | Header package for the target kernel |
| `pve_i915_sriov_dkms_force` | `false` | Force various actions |
| `pve_i915_sriov_dkms_force_git_clone` | `true` | Force git clone |
| `pve_i915_sriov_dkms_force_dkms_install` | `{{ pve_i915_sriov_dkms_force }}` | Force DKMS install |
| `pve_i915_sriov_dkms_force_download_adlp_dmc` | `{{ pve_i915_sriov_dkms_force }}` | Force download ADLP DMC |
| `pve_i915_sriov_dkms_assert_kernel_ver` | `{{ pve_i915_sriov_dkms_kern_ver.split('.')[0:2] \| join('.') }}` | Kernel version assertion |
| `pve_i915_sriov_dkms_assert_min_kernel_ver` | `"6.18"` | Minimum kernel version |
| `pve_i915_sriov_dkms_assert_max_kernel_ver` | `"7.3"` | Maximum kernel version |
| `pve_i915_sriov_dkms_sysfs_file` | `"/etc/sysfs.d/i915-sriov-dkms.conf"` | Sysfs file path |
| `pve_i915_sriov_dkms_sysfs_device_sriov_numvfs` | `{{ pve_i915_sriov_dkms_sysfs_device_path }}/sriov_numvfs` | Sysfs device path for SR-IOV VFs |
| `pve_i915_sriov_dkms_max_vfs` | `"7"` | Maximum VFs |
| `pve_i915_sriov_dkms_block_vfs` | `false` | Bind i915 VFs to `vfio-pci` on the host so only guests use them |
| `pve_i915_sriov_dkms_vfio_modules_load_file` | `"/etc/modules-load.d/vfio.conf"` | vfio-pci module-load configuration path |
| `pve_i915_sriov_dkms_vfio_udev_rules_file` | `"/etc/udev/rules.d/99-i915-vf-vfio.rules"` | udev rule path for binding i915 VFs to `vfio-pci` |
| `pve_i915_sriov_dkms_vf_vendor_id` | `"0x8086"` | PCI vendor ID matched by the VF udev rule |
| `pve_i915_sriov_dkms_vf_device_id` | detected from PF sysfs `device` | PCI device ID matched by the VF udev rule |
| `pve_i915_sriov_dkms_pf_pci_addr` | `{{ pve_i915_sriov_dkms_sysfs_device_path \| basename }}` | iGPU Physical Function PCI address |
| `pve_i915_sriov_dkms_vf_pci_kernel_pattern` | derived from PF PCI address and `pve_i915_sriov_dkms_max_vfs` | udev `KERNEL` pattern for i915 VFs |
| `pve_i915_sriov_dkms_install_method` | `git` | Driver installation method (`git` or `deb`) |
| `pve_i915_sriov_dkms_deb_url` | Versioned amd64 release asset on GitHub | Debian package URL |
| `pve_i915_sriov_dkms_deb_checksum` | SHA-256 of the pinned asset | Checksum in `sha256:<hex>` format |
| `pve_i915_sriov_dkms_pkg_ver` | `"2026.11.26"` | Package version |
| `pve_i915_sriov_dkms_git_repo` | `"https://github.com/strongtz/i915-sriov-dkms.git"` | Git repository URL |
| `pve_i915_sriov_dkms_git_version` | `{{ pve_i915_sriov_dkms_pkg_ver }}` | Git tag, branch or commit |
| `pve_i915_sriov_dkms_dest_dir` | `/usr/src/i915-sriov-dkms-{{ pve_i915_sriov_dkms_pkg_ver }}` | Destination directory |
| `pve_i915_sriov_dkms_conf_file` | `{{ pve_i915_sriov_dkms_dest_dir }}/dkms.conf` | Configuration file path |
| `pve_i915_sriov_dkms_patches` | `[]` | Git builds only. Each entry has a role file (`file`) and kernel regex (`match`) |
| `pve_i915_sriov_dkms_patch_dir` | `{{ pve_i915_sriov_dkms_dest_dir }}/patches` | Patch directory |
| `pve_i915_sriov_dkms_repo_non_free_firmware_url` | `"http://deb.debian.org/debian"` | Non-free firmware repository URL |
| `pve_i915_sriov_dkms_repo_non_free_firmware` | `deb {{ pve_i915_sriov_dkms_repo_non_free_firmware_url }} {{ ansible_facts['distribution_release'] }} non-free-firmware` | Non-free firmware repository |
| `pve_i915_sriov_dkms_repo_non_free_driver_url` | `"http://deb.debian.org/debian"` | Non-free driver repository URL |
| `pve_i915_sriov_dkms_repo_non_free_driver` | `deb {{ pve_i915_sriov_dkms_repo_non_free_driver_url }} {{ ansible_facts['distribution_release'] }} non-free` | Non-free driver repository |
| `pve_i915_sriov_dkms_repo_filename` | `"non-free"` | Repository filename |
| `pve_i915_sriov_dkms_adlp_dmc_url` | `"https://git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git/plain/i915/adlp_dmc.bin"` | ADLP DMC URL |
| `pve_i915_sriov_dkms_adlp_dmc_dest` | `"/lib/firmware/i915/adlp_dmc.bin"` | ADLP DMC destination |
| `pve_i915_sriov_dkms_bootloader` | `grub` | Select `grub` or `systemd-boot` |
| `pve_i915_sriov_dkms_cmdline_file` | `/etc/kernel/cmdline` | Proxmox systemd-boot kernel command line |
| `pve_i915_sriov_dkms_reboot` | `true` | Allow the reboot handler to activate changes |
| `pve_i915_sriov_dkms_grub_config` | `"/etc/default/grub"` | Grub configuration file path |
| `pve_i915_sriov_dkms_grub_params` | list of parameters including `intel_iommu=on`, `iommu=pt`, `i915.enable_guc=3`, `i915.max_vfs=7`, and `module_blacklist=xe` | Kernel parameters for either bootloader. The VF count follows `pve_i915_sriov_dkms_max_vfs` |

## Dependencies

The role uses Ansible's built-in modules. It installs the target kernel headers, build tools and `python3-debian` on the host. It enables missing Debian non-free components using deb822 source files and keeps custom one-line source definitions in the configured `.list` file.

## Example Playbook

```yaml
- name: Install the release package on Proxmox hosts
  hosts: pve
  roles:
    - role: ktooi.pve_i915_sriov_dkms
      vars:
        pve_i915_sriov_dkms_install_method: deb
```

## Installation

```sh
ansible-galaxy install ktooi.pve_i915_sriov_dkms
```

## Usage

Ensure that you have met all requirements and then include this role in your playbook as shown in the example. Customize variables as needed.

### Optional: Block VFs on the host

The upstream i915-sriov-dkms PVE host guide treats this as an optional configuration, but highly recommends binding VFs to `vfio-pci` for host stability and performance because VFs are intended for guest virtual machines rather than host use. This role keeps the feature disabled by default for backward compatibility and to avoid changing PCI driver binding unexpectedly during an upgrade. For typical VM/LXC passthrough hosts, enable it explicitly with:

```yaml
pve_i915_sriov_dkms_block_vfs: true
```

When enabled, the role loads `vfio-pci`, creates a udev rule for the i915 VF PCI functions, regenerates initramfs, and reboots via the existing handlers. Leave it disabled only if you intentionally manage VF binding elsewhere or need the host to see the VFs for troubleshooting or validation.

## Authors

* **Kodai Tooi** [GitHub](https://github.com/ktooi), [Qiita](https://qiita.com/ktooi)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details

## Changelog

### v1.0.0
- Initial release

## Contribution Guidelines

Please open issues or submit pull requests for any bugs or feature requests. Contributions are welcome!

This `README.md` provides a comprehensive overview of the Ansible role, its variables, usage, and other essential information for users.
