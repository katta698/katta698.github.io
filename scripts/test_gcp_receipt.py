"""Regression tests for receipt verification with a throwaway RSA key."""
import base64
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import check_gcp_identifiers as check


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.post = self.root/"posts/test.html"
        self.post.parent.mkdir()
        self.pic = self.root/"blog/assets/screenshots/example.png"
        self.pic.parent.mkdir(parents=True)
        self.pic.write_bytes(b"original")
        self.key = self.root/"temporary.pem"
        self.exe = shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe"
        self.ssl("genpkey","-algorithm","RSA","-out",str(self.key))
        pub = self.ssl("pkey","-in",str(self.key),"-pubout")
        mock = patch.object(check,"PUBLIC_KEY",pub)
        mock.start()
        self.addCleanup(mock.stop)
        self.source = b'---\nlabels: [GCP Weekly Lab]\n---\n<img src="/blog/assets/screenshots/example.png">'
        self.signed = self.sign(self.source)

    def ssl(self,*args,data=b""):
        return subprocess.run([self.exe,*args],input=data,capture_output=True,check=True).stdout

    def sign(self, data):
        message = check.payload(self.root,self.post.name,data)
        signature = self.ssl("dgst","-sha256","-sign",str(self.key),data=message)
        return b"---\n"+check.RECEIPT+base64.b64encode(signature)+b"\n"+data[4:]

    def verify(self,data):
        self.post.write_bytes(data)
        check.verify_ci(self.root,[(self.post.name,data.decode())])

    def test_valid_and_tampered(self):
        self.verify(self.signed)
        for data in [self.source,self.signed+b"!",self.signed.replace(check.RECEIPT,check.RECEIPT+b"?")]:
            with self.assertRaises(ValueError):
                self.verify(data)
        self.pic.write_bytes(b"modified")
        with self.assertRaises(ValueError):
            self.verify(self.signed)
        self.pic.unlink()
        with self.assertRaises(OSError):
            self.verify(self.signed)

    def test_shape_even_when_signed(self):
        with self.assertRaisesRegex(ValueError,"pattern"):
            self.verify(self.sign(self.source+b" projects/123456789012"))

    def test_other_name_or_policy(self):
        self.post=self.post.with_name("renamed.html")
        with self.assertRaises(ValueError):
            self.verify(self.signed)
        self.post=self.post.with_name("test.html")
        with patch.object(check,"__file__",str(self.pic)), self.assertRaises(ValueError):
            self.verify(self.signed)


if __name__ == "__main__":
    unittest.main()
