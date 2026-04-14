package com.hybridenc.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import jakarta.annotation.PostConstruct;
import java.security.*;
import java.security.spec.*;
import java.util.Base64;
import java.util.concurrent.ConcurrentHashMap;
import javax.crypto.Cipher;
import java.nio.file.*;

@Service
public class RSAService {

    private static final Logger log = LoggerFactory.getLogger(RSAService.class);
    private static final String TRANSFORM = "RSA/ECB/OAEPWithSHA-256AndMGF1Padding";

    @Value("${rsa.keys.path:/tmp/rsa-keys}")
    private String keysPath;

    private PublicKey  publicKey;
    private PrivateKey privateKey;

    // key-id → encrypted AES key
    private final ConcurrentHashMap<String, String> store = new ConcurrentHashMap<>();

    @PostConstruct
    public void init() throws Exception {
        Path dir = Paths.get(keysPath);
        Files.createDirectories(dir);
        Path pub = dir.resolve("public.pem");
        Path prv = dir.resolve("private.pem");

        if (Files.exists(pub) && Files.exists(prv)) {
            loadKeys(pub, prv);
        } else {
            generateKeys(pub, prv);
        }
        log.info("RSA-2048 keys ready at {}", keysPath);
    }

    public String encryptAESKey(String aesKeyB64, String keyId) throws Exception {
        byte[] aesBytes = Base64.getDecoder().decode(aesKeyB64);
        Cipher c = Cipher.getInstance(TRANSFORM);
        c.init(Cipher.ENCRYPT_MODE, publicKey);
        String encrypted = Base64.getEncoder().encodeToString(c.doFinal(aesBytes));
        store.put(keyId, encrypted);
        log.info("AES key encrypted for keyId={}", keyId);
        return encrypted;
    }

    public String decryptAESKey(String encryptedB64, String keyId) throws Exception {
        byte[] encBytes = Base64.getDecoder().decode(encryptedB64);
        Cipher c = Cipher.getInstance(TRANSFORM);
        c.init(Cipher.DECRYPT_MODE, privateKey);
        log.info("AES key decrypted for keyId={}", keyId);
        return Base64.getEncoder().encodeToString(c.doFinal(encBytes));
    }

    public String getPublicKeyB64() {
        return Base64.getEncoder().encodeToString(publicKey.getEncoded());
    }

    // ── private helpers ────────────────────────────────────────────────────

    private void generateKeys(Path pub, Path prv) throws Exception {
        KeyPairGenerator gen = KeyPairGenerator.getInstance("RSA");
        gen.initialize(2048, new SecureRandom());
        KeyPair kp = gen.generateKeyPair();
        publicKey  = kp.getPublic();
        privateKey = kp.getPrivate();

        writePem(pub, "PUBLIC KEY",  publicKey.getEncoded());
        writePem(prv, "PRIVATE KEY", privateKey.getEncoded());
        log.info("Generated new RSA-2048 key pair");
    }

    private void loadKeys(Path pub, Path prv) throws Exception {
        KeyFactory kf = KeyFactory.getInstance("RSA");
        publicKey  = kf.generatePublic(new X509EncodedKeySpec(readPem(pub)));
        privateKey = kf.generatePrivate(new PKCS8EncodedKeySpec(readPem(prv)));
        log.info("Loaded existing RSA keys");
    }

    private void writePem(Path path, String label, byte[] data) throws Exception {
        String pem = "-----BEGIN " + label + "-----\n"
                + Base64.getMimeEncoder(64, new byte[]{'\n'}).encodeToString(data)
                + "\n-----END " + label + "-----";
        Files.writeString(path, pem, StandardOpenOption.CREATE_NEW);
    }

    private byte[] readPem(Path path) throws Exception {
        String pem = Files.readString(path)
                .replaceAll("-----BEGIN .*?-----", "")
                .replaceAll("-----END .*?-----", "")
                .replaceAll("\\s", "");
        return Base64.getDecoder().decode(pem);
    }
}
