package com.hybridenc.controller;

import com.hybridenc.service.RSAService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.MockMvc;

import java.util.Base64;

import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(KeyController.class)
@TestPropertySource(properties = "SERVICE_API_KEY=test-key-for-tests")
class KeyControllerTest {

    @Autowired
    MockMvc mockMvc;

    @MockBean
    RSAService rsaService;

    private static final String VALID_KEY = "X-Service-Key";
    private static final String API_KEY   = "test-key-for-tests";
    private static final String FAKE_ENC  = Base64.getEncoder().encodeToString("fake-encrypted".getBytes());
    private static final String FAKE_AES  = Base64.getEncoder().encodeToString(new byte[32]);

    // ── Health ────────────────────────────────────────────────────────────────

    @Test
    void healthCheck() throws Exception {
        mockMvc.perform(get("/api/keys/health"))
               .andExpect(status().isOk())
               .andExpect(jsonPath("$.status").value("ok"));
    }

    // ── Encrypt ───────────────────────────────────────────────────────────────

    @Test
    void encryptKey_success() throws Exception {
        when(rsaService.encryptAESKey(anyString(), anyString()))
            .thenReturn(FAKE_ENC);

        mockMvc.perform(post("/api/keys/encrypt")
                .header(VALID_KEY, API_KEY)
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"aesKey\":\"" + FAKE_AES + "\",\"keyId\":\"test-uuid\"}"))
               .andExpect(status().isOk())
               .andExpect(jsonPath("$.encryptedAesKey").value(FAKE_ENC))
               .andExpect(jsonPath("$.keyId").value("test-uuid"));
    }

    @Test
    void encryptKey_missingApiKey_returns401() throws Exception {
        mockMvc.perform(post("/api/keys/encrypt")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"aesKey\":\"abc\",\"keyId\":\"id\"}"))
               .andExpect(status().isUnauthorized());
    }

    @Test
    void encryptKey_missingBody_returns400() throws Exception {
        mockMvc.perform(post("/api/keys/encrypt")
                .header(VALID_KEY, API_KEY)
                .contentType(MediaType.APPLICATION_JSON)
                .content("{}"))
               .andExpect(status().isBadRequest());
    }

    // ── Decrypt ───────────────────────────────────────────────────────────────

    @Test
    void decryptKey_success() throws Exception {
        when(rsaService.decryptAESKey(anyString(), anyString()))
            .thenReturn(FAKE_AES);

        mockMvc.perform(post("/api/keys/decrypt")
                .header(VALID_KEY, API_KEY)
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"encryptedAesKey\":\"" + FAKE_ENC + "\",\"keyId\":\"test-uuid\"}"))
               .andExpect(status().isOk())
               .andExpect(jsonPath("$.aesKey").value(FAKE_AES));
    }

    @Test
    void decryptKey_missingApiKey_returns401() throws Exception {
        mockMvc.perform(post("/api/keys/decrypt")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"encryptedAesKey\":\"abc\",\"keyId\":\"id\"}"))
               .andExpect(status().isUnauthorized());
    }

    // ── Public Key ────────────────────────────────────────────────────────────

    @Test
    void getPublicKey_success() throws Exception {
        when(rsaService.getPublicKeyB64()).thenReturn("base64pubkey==");

        mockMvc.perform(get("/api/keys/public")
                .header(VALID_KEY, API_KEY))
               .andExpect(status().isOk())
               .andExpect(jsonPath("$.publicKey").value("base64pubkey=="))
               .andExpect(jsonPath("$.algorithm").value("RSA-2048"));
    }
}
