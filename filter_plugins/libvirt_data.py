#!/usr/bin/python

# Data shaping the role's tasks need, kept out of Jinja so that unit tests can
# check it without Ansible: see tests/unit/test_libvirt_data.py.


from ansible.errors import AnsibleFilterError


def _to_int(value):
    """Convert as Jinja's ``int`` filter does: an int, else a float cut, else 0."""
    try:
        return int(value)
    except (TypeError, ValueError):
        try:
            return int(float(value))
        except (TypeError, ValueError, OverflowError):
            return 0


class FilterModule(object):
    def filters(self):
        return {
            'libvirt_ancestor_dirs': self.libvirt_ancestor_dirs,
            'libvirt_dnsmasq_interfaces': self.libvirt_dnsmasq_interfaces,
            'libvirt_listens': self.libvirt_listens,
            'libvirt_volumes_to_create': self.libvirt_volumes_to_create,
            'libvirt_wanted': self.libvirt_wanted,
        }

    def libvirt_wanted(self, items, states, exclude=False):
        """Keep the items an inventory asks to exist.

        An item without a ``state`` is kept. One with a ``state`` is kept when
        it is in ``states``, or, with ``exclude``, when it is not. The items
        without a ``state`` come first, then the others, each in the order of
        the inventory.
        """
        stateless = [item for item in items if 'state' not in item]
        stated = [item for item in items
                  if 'state' in item and (item['state'] in states) != exclude]
        return stateless + stated

    def libvirt_listens(self, config, protocol):
        """Tell whether ``libvirtd.listen_<protocol>`` is 1 in ``config``."""
        libvirtd = (config or {}).get('libvirtd') or {}
        return _to_int(libvirtd.get('listen_' + protocol, 0)) == 1

    def libvirt_ancestor_dirs(self, path, home):
        """List the directories from ``home`` down to the one that holds ``path``.

        ``path`` itself is left out. ``path`` must be under ``home``.
        """
        parts = path.split('/')
        first = len(home.split('/'))
        return ['/'.join(parts[:i]) for i in range(first, len(parts))]

    def libvirt_dnsmasq_interfaces(self, facts, types):
        """List the devices of ``types`` that dnsmasq must bind.

        Ansible names a fact after an interface with ``-`` replaced by ``_``.
        The ``vnet`` devices of running guests are left out.
        """
        devices = []
        for name in facts.get('interfaces', []):
            key = name.replace('-', '_')
            if key.startswith('vnet'):
                continue
            if key not in facts:
                raise AnsibleFilterError(
                    'libvirt_dnsmasq_interfaces: no fact for the interface %s' % name)
            if facts[key].get('type') in types and 'device' in facts[key]:
                devices.append(facts[key]['device'])
        return devices

    def libvirt_volumes_to_create(self, volumes, domains, default_format):
        """Add to ``volumes`` the volume each non-block disk of ``domains`` needs."""
        result = list(volumes)
        for domain in domains:
            for disk in domain.get('disks') or []:
                if disk.get('type', 'volume') != 'volume':
                    continue
                result.append({
                    'name': disk['name'],
                    'pool': disk.get('pool', 'default'),
                    'capacity': disk.get('capacity', '10G'),
                    'target': {'format': {'type': disk.get('format', default_format)}},
                })
        return result
