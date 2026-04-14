package com.hybridenc.service;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.test.util.ReflectionTestUtils;

import java.nio.file.Path;
import java.security.SecureRandom;
import java.util.Base64;

import static org.junit.jupiter.api.Assertions.*;

class RSAServiceTest {

    private RSAService rsaService;

    @TempDir
    Path tempDir;

    @BeforeEach
    void setUp() throws Exception {
        rsaService = new RSAService();
        ReflectionTestUtils.setField(rsaService, "keysPath", tempDir.toString());
        rsaService.init();  // generates keys into tempDir
    }

    @Test
    void testEncryptAndDecryptRoundTrip() throws Exception {
        // Generate a random 32-byte AES key
        byte[] aesKeyBytes = new byte[32];
        new SecureRandom().nextBytes(aesKeyBytes);
        String aesKeyB64 = Base64.getEncoder().encodeToString(aesKeyBytes);
        String keyId = "test-key-001";

        // Encrypt
        String encrypted = rsaService.encryptAESKey(aesKeyB64, keyId);
        assertNotNull(encrypted);
        assertFalse(encrypted.isEmpty());

        // Decrypt
        String decrypted = rsaService.decryptAESKey(encrypted, keyId);
        assertEquals(aesKeyB64, decrypted, "Decrypted key must match original");
    }

    @Test
    void testEncryptedKeyDiffersFromOriginal() throws Exception {
        byte[] aesKey = new byte[32];
        new SecureRandom().nextBytes(aesKey);
        String aesKeyB64 = Base64.getEncoder().encodeToString(aesKey);

        String encrypted = rsaService.encryptAESKey(aesKeyB64, "key-diff-test");
        assertNotEquals(aesKeyB64, encrypted, "Encrypted key must differ from plaintext");
    }

    @Test
    void testDifferentEncryptionsForSameKey() throws Exception {
        // OAEP padding is probabilistic — same input produces different ciphertext
        byte[] aesKey = new byte[32];
        new SecureRandom().nextBytes(aesKey);
        String aesKeyB64 = Base64.getEncoder().encodeToString(aesKey);

        String enc1 = rsaService.encryptAESKey(aesKeyB64, "oaep-test-1");
        String enc2 = rsaService.encryptAESKey(aesKeyB64, "oaep-test-2");
        assertNotEquals(enc1, enc2, "OAEP should produce different ciphertext each time");
    }

    @Test
    void testPublicKeyNotEmpty() {
        String pubKey = rsaService.getPublicKeyB64();
        assertNotNull(pubKey);
        assertFalse(pubKey.isEmpty());
        // Should be valid Base64
        assertDoesNotThrow(() -> Base64.getDecoder().decode(pubKey));
    }

    @Test
    void testKeysReloadedFromDisk() throws Exception {
        // Second instance with same tempDir should load existing keys
        RSAService second = new RSAService();
        ReflectionTestUtils.setField(second, "keysPath", tempDir.toString());
        second.init();

        // The reloaded service should produce same public key
        assertEquals(
            rsaService.getPublicKeyB64(),
            second.getPublicKeyB64(),
            "Reloaded public key must match original"
        );
    }

    @Test
    void testDecryptWithWrongKeyFails() throws Exception {
        byte[] aesKey = new byte[32];
        new SecureRandom().nextBytes(aesKey);
        String aesKeyB64 = Base64.getEncoder().encodeToString(aesKey);

        // Encrypt with this service's public key
        String encrypted = rsaService.encryptAESKey(aesKeyB64, "wrong-key-test");

        // Try to decrypt with a different RSA key pair
        RSAService otherService = new RSAService();
        ReflectionTestUtils.setField(otherService, "keysPath", tempDir.resolve("other").toString());
        otherService.init();

        assertThrows(Exception.class,
            () -> otherService.decryptAESKey(encrypted, "wrong-key-test"),
            "Decrypting with wrong private key must fail"
        );
    }
}
