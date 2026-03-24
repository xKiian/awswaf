import binascii
import hashlib
import unittest

from awswaf.verify import (
    CHALLENGE_TYPES,
    _check,
    compute_scrypt_nonce,
    hash_pow,
    scrypt_func,
)


class TestCheck(unittest.TestCase):
    def test_all_zeros_meets_any_difficulty(self):
        digest = b"\x00" * 32
        for d in range(1, 17):
            self.assertTrue(_check(digest, d))

    def test_no_leading_zeros_fails_difficulty_1(self):
        digest = b"\xff" + b"\x00" * 31
        self.assertFalse(_check(digest, 1))

    def test_difficulty_zero_always_passes(self):
        self.assertTrue(_check(b"\xff" * 32, 0))

    def test_exact_full_bytes(self):
        # difficulty=8 requires first byte to be 0x00
        self.assertTrue(_check(b"\x00" + b"\xff" * 31, 8))
        self.assertFalse(_check(b"\x01" + b"\xff" * 31, 8))

    def test_partial_bits(self):
        # difficulty=4 requires top 4 bits of first byte to be 0
        self.assertTrue(_check(b"\x0f" + b"\xff" * 31, 4))  # 0000_1111
        self.assertFalse(_check(b"\x10" + b"\xff" * 31, 4))  # 0001_0000

    def test_full_plus_partial(self):
        # difficulty=10 = 1 full zero byte + top 2 bits of second byte
        self.assertTrue(_check(b"\x00\x3f" + b"\xff" * 30, 10))  # 0x3f = 0011_1111
        self.assertFalse(_check(b"\x00\x40" + b"\xff" * 30, 10))  # 0x40 = 0100_0000


class TestHashPow(unittest.TestCase):
    def test_known_nonce(self):
        # Precomputed: hash_pow("testchallenge", "ABCD1234", 4) == "3"
        result = hash_pow("testchallenge", "ABCD1234", 4)
        self.assertEqual(result, "3")

    def test_result_is_valid(self):
        challenge = "testchallenge"
        checksum = "ABCD1234"
        difficulty = 4
        nonce = hash_pow(challenge, checksum, difficulty)
        digest = hashlib.sha256(
            (challenge + checksum + nonce).encode()
        ).digest()
        self.assertTrue(_check(digest, difficulty))

    def test_difficulty_1(self):
        nonce = hash_pow("a", "b", 1)
        digest = hashlib.sha256(("ab" + nonce).encode()).digest()
        self.assertTrue(_check(digest, 1))


class TestScryptFunc(unittest.TestCase):
    def test_known_output(self):
        # Precomputed: matches both pyscrypt and hashlib.scrypt
        result = scrypt_func("testinput", "testsalt", 128)
        self.assertEqual(result, "1622e0d8b874b6b1c6671eadb64175bc")

    def test_deterministic(self):
        r1 = scrypt_func("hello", "world", 128)
        r2 = scrypt_func("hello", "world", 128)
        self.assertEqual(r1, r2)

    def test_different_inputs_differ(self):
        r1 = scrypt_func("input1", "salt", 128)
        r2 = scrypt_func("input2", "salt", 128)
        self.assertNotEqual(r1, r2)


class TestComputeScryptNonce(unittest.TestCase):
    def test_known_nonce(self):
        # Precomputed: compute_scrypt_nonce("test", "SALT", 1) == "0"
        result = compute_scrypt_nonce("test", "SALT", 1)
        self.assertEqual(result, "0")

    def test_result_is_valid(self):
        challenge = "test"
        salt = "SALT"
        difficulty = 1
        nonce = compute_scrypt_nonce(challenge, salt, difficulty)
        combined = challenge + salt + nonce
        digest_hex = scrypt_func(combined, salt, 128)
        digest = binascii.unhexlify(digest_hex)
        self.assertTrue(_check(digest, difficulty))


class TestChallengeTypes(unittest.TestCase):
    def test_scrypt_key_maps_to_compute_scrypt_nonce(self):
        key = "h72f957df656e80ba55f5d8ce2e8c7ccb59687dba3bfb273d54b08a261b2f3002"
        self.assertIs(CHALLENGE_TYPES[key], compute_scrypt_nonce)

    def test_hashpow_key_maps_to_hash_pow(self):
        key = "h7b0c470f0cfe3a80a9e26526ad185f484f6817d0832712a4a37a908786a6a67f"
        self.assertIs(CHALLENGE_TYPES[key], hash_pow)

    def test_mp_verify_key(self):
        key = "ha9faaffd31b4d5ede2a2e19d2d7fd525f66fee61911511960dcbb52d3c48ce25"
        self.assertEqual(CHALLENGE_TYPES[key], "mp_verify")


if __name__ == "__main__":
    unittest.main()
