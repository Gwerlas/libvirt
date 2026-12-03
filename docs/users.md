Users
=====

`libvirt_users` grants users access to libvirt. It takes a list of dictionaries;
each entry lets the user run VMs in their own `qemu:///session` and,
optionally, drive the system daemon and deploy their personal TLS client
credentials.

| Key             | Description                                                                                            |
| --------------- | ------------------------------------------------------------------------------------------------------ |
| `name`          | User name to add to the kvm group                                                                      |
| `system_daemon` | `true` adds the user to the libvirt group too, to drive `qemu:///system`. Defaults to `false`          |
| `ca_file`       | Path **on the controller** to the CA certificate, deployed to `~/.pki/cacert.pem`                      |
| `clientcert`    | Path **on the controller** to the user client certificate, deployed to `~/.pki/libvirt/clientcert.pem` |
| `clientkey`     | Path **on the controller** to the user client private key, deployed to `~/.pki/libvirt/clientkey.pem`  |

It defaults to `[]`: no user is granted anything, the account Ansible
connects as included. Each entry gets:

| Group     | Given to                            | What it opens                                                                  |
| --------- | ----------------------------------- | ------------------------------------------------------------------------------ |
| `kvm`     | every entry                         | `/dev/kvm`, which every user running VMs needs, in their session or not        |
| `libvirt` | an entry with `system_daemon: true` | the system daemon: define VMs, networks and pools on the host, as good as root |

The role puts no user in the group the system daemon's QEMU runs as: libvirt
hands each disk to QEMU while a VM runs. Every entry also gets a `default`
pool for its `qemu:///session`, set to autostart. To run as a user other than
the one Ansible connects as, the role installs `acl`, which Ansible needs on
the host.

A user who only runs VMs in their session needs nothing more; one who also
manages the host's VMs asks for the system daemon:

```yaml
libvirt_users:
  - name: agent
  - name: "{{ ansible_facts.user_id }}"
    system_daemon: true
```

A user whose VMs must run without a login session needs linger
(`loginctl enable-linger`): reached with no login session and no user manager,
the session daemon of a RHEL-like host cannot start a VM. The role does not
enable it.

A group the role adds reaches a user's processes only when they start. A user
manager already running when the role adds its user to `kvm`, lingering or
held by an open session, keeps the groups it had: where `/dev/kvm` is not open
to every user, as on Debian, its session daemon cannot start a VM until the
manager starts again: once the user's last session ends, for a user without
linger, or after `systemctl restart user@<uid>`.

The role only adds users to groups: removing an entry later, never listing a
user who was granted access before, or dropping `system_daemon: true`, leaves their
memberships as they are. A user already in `libvirt` or `qemu` stays in it.

Provisioning (`libvirt_pools`, `libvirt_networks`, `libvirt_domains`, …) over
`qemu:///system` runs as the account Ansible connects as, with no privilege
escalation. Unless that account is root, it has to be in this list with
`system_daemon: true`.

On Gentoo the `libvirt` group is not shipped with the daemon: it comes from the
`policykit` USE flag on `app-emulation/libvirt`, which the role requests only
when an entry has `system_daemon: true`. Without one, the daemon there stays
reachable by root alone, its socket owned `root:root`.

Granting access to a new user on an already provisioned host does not need a full
role run: `--tags users` covers everything the list drives — the `libvirt` group,
the backend group (`kvm`), the user's `qemu:///session` default pool and
their TLS client credentials.

```sh
ansible-playbook site.yml --tags users
```

Deploying the `ca_file` / `clientcert` / `clientkey` keys lets a user reach a
remote daemon over TLS from their own session; see the
[per-user client credentials](tls.md#per-user-client-credentials) section of the
TLS documentation. An entry that does not set `system_daemon: true` may carry `ca_file`,
`clientcert` and `clientkey`. These files are read by the user's own `virsh`, not the
daemon, so they are deployed least-privilege: owned by the user, the private key
in mode `0400`, with no qemu group or system SELinux label.
