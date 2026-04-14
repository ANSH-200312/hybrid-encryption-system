package com.hybridenc.controller;

import com.hybridenc.service.RSAService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.Instant;
import java.util.Map;

@RestController
@RequestMapping("/api/keys")
public class KeyController {

    private static final Logger log = LoggerFactory.getLogger(KeyController.class);

    @Autowired RSAService rsa;

    // POST /api/keys/encrypt
    @PostMapping("/encrypt")
    public ResponseEntity<?> encrypt(@RequestBody Map<String, String> body) {
        String aesKey = body.get("aesKey");
        String keyId  = body.get("keyId");

        if (aesKey == null || keyId == null)
            return ResponseEntity.badRequest().body(Map.of("error", "aesKey and keyId required"));

        try {
            String encrypted = rsa.encryptAESKey(aesKey, keyId);
            return ResponseEntity.ok(Map.of(
                "encryptedAesKey", encrypted,
                "keyId", keyId,
                "timestamp", Instant.now().toString()
            ));
        } catch (Exception e) {
            log.error("Encrypt error: {}", e.getMessage());
            return ResponseEntity.internalServerError().body(Map.of("error", e.getMessage()));
        }
    }

    // POST /api/keys/decrypt
    @PostMapping("/decrypt")
    public ResponseEntity<?> decrypt(@RequestBody Map<String, String> body) {
        String encKey = body.get("encryptedAesKey");
        String keyId  = body.get("keyId");

        if (encKey == null || keyId == null)
            return ResponseEntity.badRequest().body(Map.of("error", "encryptedAesKey and keyId required"));

        try {
            String aesKey = rsa.decryptAESKey(encKey, keyId);
            return ResponseEntity.ok(Map.of(
                "aesKey", aesKey,
                "keyId", keyId
            ));
        } catch (Exception e) {
            log.error("Decrypt error: {}", e.getMessage());
            return ResponseEntity.internalServerError().body(Map.of("error", e.getMessage()));
        }
    }

    // GET /api/keys/public
    @GetMapping("/public")
    public ResponseEntity<?> publicKey() {
        return ResponseEntity.ok(Map.of("publicKey", rsa.getPublicKeyB64(), "algorithm", "RSA-2048"));
    }

    // GET /api/health
    @GetMapping("/health")
    public ResponseEntity<?> health() {
        return ResponseEntity.ok(Map.of("status", "ok", "service", "java-rsa"));
    }
}
