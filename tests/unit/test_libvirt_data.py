"""Unit tests for the ``libvirt_data`` filter plugin.

Run from the role root with::

    python -m pytest tests/unit
"""

import os
import sys
import unittest

from ansible.errors import AnsibleFilterError

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'filter_plugins'))

from libvirt_data import FilterModule  # noqa: E402

F = FilterModule()

FACTS = {
    'interfaces': ['lo', 'eth0', 'br-lan', 'vnet0', 'virbr0'],
    'lo': {'device': 'lo', 'type': 'loopback'},
    'eth0': {'device': 'eth0', 'type': 'ether'},
    'br_lan': {'device': 'br-lan', 'type': 'bridge'},
    'vnet0': {'device': 'vnet0', 'type': 'ether'},
    'virbr0': {'device': 'virbr0', 'type': 'bridge'},
}


def names(items):
    return [item['name'] for item in items]


class WantedTest(unittest.TestCase):
    def test_keeps_items_without_state_and_those_in_states(self):
        items = [
            {'name': 'a'},
            {'name': 'b', 'state': 'active'},
            {'name': 'c', 'state': 'present'},
            {'name': 'd', 'state': 'absent'},
        ]
        self.assertEqual(names(F.libvirt_wanted(items, ['active', 'present'])), ['a', 'b', 'c'])

    def test_exclude_drops_the_listed_states(self):
        items = [{'name': 'a'}, {'name': 'b', 'state': 'absent'}, {'name': 'c', 'state': 'active'}]
        self.assertEqual(names(F.libvirt_wanted(items, ['absent'], exclude=True)), ['a', 'c'])

    def test_lists_the_items_without_state_first(self):
        items = [
            {'name': 'a', 'state': 'active'},
            {'name': 'b'},
            {'name': 'c', 'state': 'present'},
            {'name': 'd'},
        ]
        self.assertEqual(names(F.libvirt_wanted(items, ['active', 'present'])), ['b', 'd', 'a', 'c'])

    def test_empty_list_gives_an_empty_list(self):
        self.assertEqual(F.libvirt_wanted([], ['active']), [])

    def test_a_none_state_is_a_state_and_is_not_wanted(self):
        items = [{'name': 'a', 'state': None}]
        self.assertEqual(F.libvirt_wanted(items, ['active']), [])
        self.assertEqual(names(F.libvirt_wanted(items, ['absent'], exclude=True)), ['a'])


class ListensTest(unittest.TestCase):
    def test_one_as_an_int_or_a_string(self):
        self.assertIs(F.libvirt_listens({'libvirtd': {'listen_tls': 1}}, 'tls'), True)
        self.assertIs(F.libvirt_listens({'libvirtd': {'listen_tls': '1'}}, 'tls'), True)

    def test_converts_as_the_jinja_int_filter_does(self):
        for value, expected in [(None, False), ('yes', False), ('', False),
                                ('1.0', True), (1.9, True), (True, True)]:
            config = {'libvirtd': {'listen_tls': value}}
            self.assertIs(F.libvirt_listens(config, 'tls'), expected, value)

    def test_false_when_the_config_or_libvirtd_is_absent_or_none(self):
        self.assertIs(F.libvirt_listens(None, 'tls'), False)
        self.assertIs(F.libvirt_listens({'libvirtd': None}, 'tls'), False)

    def test_false_when_unset_or_not_one(self):
        self.assertIs(F.libvirt_listens({}, 'tls'), False)
        self.assertIs(F.libvirt_listens({'libvirtd': {}}, 'tls'), False)
        self.assertIs(F.libvirt_listens({'libvirtd': {'listen_tls': 0}}, 'tls'), False)
        self.assertIs(F.libvirt_listens({'libvirtd': {'listen_tls': 1}}, 'tcp'), False)


class AncestorDirsTest(unittest.TestCase):
    def test_run_from_the_home_to_the_pool_parent(self):
        result = F.libvirt_ancestor_dirs('/home/u/.local/share/pool', '/home/u')
        self.assertEqual(result, ['/home/u', '/home/u/.local', '/home/u/.local/share'])

    def test_pool_right_under_the_home_gives_the_home(self):
        self.assertEqual(F.libvirt_ancestor_dirs('/home/u/pool', '/home/u'), ['/home/u'])

    def test_path_equal_to_the_home_gives_nothing(self):
        self.assertEqual(F.libvirt_ancestor_dirs('/home/u', '/home/u'), [])

    def test_trailing_slash_adds_the_directory_itself(self):
        self.assertEqual(F.libvirt_ancestor_dirs('/home/u/pool/', '/home/u'),
                         ['/home/u', '/home/u/pool'])


class DnsmasqInterfacesTest(unittest.TestCase):
    def test_follow_the_types_and_skip_guest_devices(self):
        self.assertEqual(F.libvirt_dnsmasq_interfaces(FACTS, ['ether']), ['eth0'])

    def test_find_a_dashed_device_by_its_fact_name(self):
        result = F.libvirt_dnsmasq_interfaces(FACTS, ['ether', 'bridge'])
        self.assertEqual(result, ['eth0', 'br-lan', 'virbr0'])

    def test_a_missing_interface_fact_is_an_error_naming_it(self):
        facts = {'interfaces': ['eth0', 'br-lan'], 'eth0': {'device': 'eth0', 'type': 'ether'}}
        with self.assertRaisesRegex(AnsibleFilterError, 'br-lan'):
            F.libvirt_dnsmasq_interfaces(facts, ['ether'])

    def test_a_fact_without_device_gives_no_item(self):
        facts = {'interfaces': ['eth0'], 'eth0': {'type': 'ether'}}
        self.assertEqual(F.libvirt_dnsmasq_interfaces(facts, ['ether']), [])


class VolumesToCreateTest(unittest.TestCase):
    def test_declared_volumes_come_first(self):
        declared = [{'name': 'x', 'pool': 'p', 'capacity': '1G'}]
        result = F.libvirt_volumes_to_create(declared, [{'disks': [{'name': 'd'}]}], 'qcow2')
        self.assertEqual(names(result), ['x', 'd'])

    def test_disk_takes_its_defaults(self):
        result = F.libvirt_volumes_to_create([], [{'disks': [{'name': 'd'}]}], 'qcow2')
        self.assertEqual(result, [{
            'name': 'd',
            'pool': 'default',
            'capacity': '10G',
            'target': {'format': {'type': 'qcow2'}},
        }])

    def test_disk_takes_its_own_values(self):
        disk = {'name': 'd', 'type': 'volume', 'pool': 'p', 'capacity': '2G', 'format': 'raw'}
        result = F.libvirt_volumes_to_create([], [{'disks': [disk]}], 'qcow2')
        self.assertEqual(result, [{
            'name': 'd',
            'pool': 'p',
            'capacity': '2G',
            'target': {'format': {'type': 'raw'}},
        }])

    def test_the_declared_list_is_not_modified(self):
        declared = [{'name': 'x'}]
        F.libvirt_volumes_to_create(declared, [{'disks': [{'name': 'd'}]}], 'qcow2')
        self.assertEqual(declared, [{'name': 'x'}])

    def test_block_disk_gets_no_volume(self):
        domains = [{'disks': [{'name': 'b', 'type': 'block'}]}]
        self.assertEqual(F.libvirt_volumes_to_create([], domains, 'qcow2'), [])

    def test_domain_without_disks_gets_no_volume(self):
        domains = [{'name': 'vm'}, {'disks': None}]
        self.assertEqual(F.libvirt_volumes_to_create([], domains, 'qcow2'), [])
