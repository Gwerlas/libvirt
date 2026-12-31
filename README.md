Libvirt
======

[![pipeline status](https://gitlab.com/yoanncolin/ansible/roles/libvirt/badges/main/pipeline.svg)](https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/commits/main)

Install, configure and provision libvirt resources.

GitLab project: [yoanncolin/ansible/roles/libvirt](https://gitlab.com/yoanncolin/ansible/roles/libvirt)

What it changes
---------------

With no variable set, the role installs libvirt with its QEMU backend and
leaves the configuration your distribution ships as it is, but for what makes
it usable right away:

- the `default` NAT network is started and set to autostart, and the `default`
  storage pool is created on `/var/lib/libvirt/images`, so a domain gets a
  network and a disk without further setup;
- where the distribution's packages do not work out of the box, the role fixes
  what stops them, and nothing more — on Debian 12, the system dnsmasq is bound
  to its own interfaces so that it leaves libvirt's networks alone. The
  settings are in `/etc/dnsmasq.d/libvirt.conf` where dnsmasq reads that
  directory (Debian, Ubuntu and the Red Hat family), and in `dnsmasq.conf`
  itself elsewhere.

One more change is made today and is on its way out, because nothing needs
it: the QEMU security driver written in `qemu.conf`.

Everything else happens only when You describe it.

Requirements
------------

The Linux base system configured with:

- SSH
- Python (for Ansible)
- Sudo, as root and as each user of `libvirt_users`
- Package manager ready to use

The role escalates to root. It also becomes each user of `libvirt_users`, for
the default pool of the `qemu` backend and for the TLS files of an entry that
sets `ca_file`, `clientcert` or `clientkey`. A sudo rule that allows root alone
fails the first time the role becomes a user. Two rules work:

```text
operator ALL=(ALL) ALL
operator ALL=(root, operator, alice) ALL
```

The first gives the operator no power beyond root's. The second suits a host
that lists its users: name root and each user of `libvirt_users`, here
`operator` and `alice`. When the operator is an entry of the list, as
[Users](docs/users.md) recommends, name it too: Ansible then runs
`sudo -u operator`.

Each user of `libvirt_users` must be listed by `getent passwd`: a local
account, or a directory with enumeration. A user that only a directory
service without enumeration (sssd or LDAP) knows is reported missing.

To hand its temporary files to an unprivileged user, Ansible needs one of
`setfacl`, pipelining or `allow_world_readable_tmpfiles`. The role installs
`acl` when an entry is a user other than the operator, so You set neither of the
other two. See [Users](docs/users.md).

The `gwerlas.system` role can help You:

```sh
ansible-galaxy install gwerlas.system
```

```yaml
- name: My playbook
  hosts: all
  roles:
    - role: gwerlas.system
    - role: gwerlas.libvirt
```

Tags
----

You can filter on some specific tasks using this tags:

- `packages`: Install the packages of the backends in `libvirt_backends` and of
  the parts of the project `libvirt_install` names
- `firewall`: Manage the firewalld services, ports and backend
- `provision`: Provision resources only
- `users`: Set users environment and permissions (groups, per-user resources and
  TLS credentials)
- `ca`: Redeploy the CA certificate and restart the daemon to apply it
- `ssl`: Redeploy the server/client certificates and restart the daemon to apply
  them

Role Variables
--------------

Every variable is documented once, in [meta/argument_specs.yml][argument-specs],
with its type, default and choices. To read them on a host, run
`ansible-doc -t role gwerlas.libvirt`. It lists the three entry points, `main`
first, each with its own variables. Add `-e provision` or `-e facts` to show
one entry point alone. The guides under [Documentation](#documentation) describe
how the variables of each feature work together.

Enabling TLS on the daemon (certificates, socket, per-user access, rotation) is
covered in the [TLS][] guide, and the firewalld rules in the [firewall][] one.

Documentation
-------------

- [TLS][] — enable TLS, deploy certificates, per-user access, rotation
- [Live migration][migration] — migrate running domains between hosts
- [Firewall][] — firewalld rules and ports
- [Users][] — grant users libvirt access
- [Pools][], [Volumes][], [Networks][] and [Domains][] — provisioning resources

Changelog
---------

What changed in each release, and what an upgrade asks of your inventory, is
in the [changelog][].

Dependencies
------------

Install these collections on your system, or list them in your
`requirements.yml`:

- `community.libvirt`, version 2.0 or later;
- `community.general`, version 8.2.0 or later;
- `ansible.posix`, with no version floor set. The role uses its `firewalld` and
  `acl` modules.

Example Playbook
----------------

Install and configure libvirt on a node:

```yaml
- name: Libvirt
  hosts: all
  roles:
    - name: gwerlas.libvirt
```

Provisioning resources, enabling TLS and live-migrating domains are covered in the
[documentation](#documentation) above.

Dry run
-------

A dry run (`ansible-playbook --check`) is for a host the role already set up. It
shows what a run would change there. On a host without libvirt, the dry run may
fail: some steps read what the packages install, and a dry run installs nothing.

A dry run does not cover every resource added to the inventory since the last
run. A new domain makes it fail at `Domains - Autostart`, and a new pool at
`Pools - Refresh` when the inventory has volumes, because neither is defined yet.
A new volume is not shown.

Limitations
-----------

### Add physical disk to domain

It's only possible to add physical disk to domain in `qemu:///system` connection

License
-------

[BSD 3-Clause License][license].

<!-- Documentation links -->
[changelog]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/CHANGELOG.md
[license]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/LICENSE
[TLS]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/docs/tls.md
[migration]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/docs/migration.md
[firewall]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/docs/firewall.md
[users]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/docs/users.md
[pools]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/docs/pools.md
[volumes]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/docs/volumes.md
[networks]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/docs/networks.md
[domains]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/docs/domains.md
[argument-specs]: https://gitlab.com/yoanncolin/ansible/roles/libvirt/-/blob/main/meta/argument_specs.yml
