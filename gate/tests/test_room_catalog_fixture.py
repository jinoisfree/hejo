"""Verify the fixture's process behavior before connecting a catalog consumer."""

import json
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest
import uuid

from gate.tests.room_catalog_fixture import install_room_catalog


class RoomCatalogFixtureTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory(prefix="hejo-catalog-"))
        self.root = Path(directory)
        self.home = self.root / "airport"
        self.home.mkdir()
        self.bin_dir = self.root / "fixture's bin"
        self.request_log = self.root / "captured request.json"
        self.request = {
            "version": 1,
            "room": "sample-room",
            "thread": "sample-thread",
            "profile": "sample-profile",
            "context": "sample-context",
        }

    def run_catalog(self, scenario):
        """Run the double the way the gate does: stdin plus the per-call authority channel (05A contract 3)."""
        install_room_catalog(self.bin_dir, scenario, self.request_log)
        payload = json.dumps(self.request).encode()
        proof = json.dumps({
            "version": 1, "purpose": "room_catalog_owner", "call_id": str(uuid.uuid4()),
            "room": self.request["room"], "profile": self.request["profile"], "thread": self.request["thread"],
        }).encode()
        parent, child = socket.socketpair()
        with parent, child:
            process = subprocess.Popen(
                ["hermes-room-catalog"], cwd=self.root, pass_fds=(child.fileno(),),
                env={"PATH": str(self.bin_dir), "HERMES_HOME": str(self.home),
                     "HEJO_ROOM_CATALOG_AUTHORITY_FD": str(child.fileno())},
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            child.close()

            def exchange():
                parent.settimeout(5)
                echoed = b""
                while len(echoed) < len(payload):
                    echoed += parent.recv(len(payload) - len(echoed))
                assert echoed == payload
                assert parent.recv(1) == b""
                parent.sendall(proof)
                parent.shutdown(socket.SHUT_WR)

            worker = threading.Thread(target=exchange)
            worker.start()
            stdout, stderr = process.communicate(payload, timeout=5)
            worker.join(5)
        return subprocess.CompletedProcess(process.args, process.returncode, stdout.decode(), stderr.decode())

    def assert_request_captured(self):
        self.assertEqual(json.loads(self.request_log.read_text(encoding="utf-8")), self.request)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_success_reports_only_synthetic_catalog_items(self):
        result = self.run_catalog("success")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout),
            {
                "version": 1,
                "items": [
                    {"kind": "tool", "id": "sample-tool", "name": "시험 도구"},
                    {"kind": "guidebook", "id": "sample-guide", "name": "시험 가이드북"},
                ],
            },
        )
        self.assert_request_captured()

    def test_unsupported_version_has_items_but_is_not_v1(self):
        result = self.run_catalog("unsupported_version")
        self.assertEqual(result.returncode, 0, result.stderr)
        response = json.loads(result.stdout)
        self.assertEqual(response["version"], 2)
        self.assertEqual([item["id"] for item in response["items"]], ["sample-tool", "sample-guide"])
        self.assert_request_captured()

    def test_missing_kit_has_no_executable_on_the_test_path(self):
        with self.assertRaises(FileNotFoundError) as missing:
            self.run_catalog("missing")
        self.assertEqual(missing.exception.filename, "hermes-room-catalog")
        self.assertFalse(self.request_log.exists())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_cli_error_exits_nonzero_without_catalog_data(self):
        result = self.run_catalog("error")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "synthetic catalog error\n")
        self.assert_request_captured()
