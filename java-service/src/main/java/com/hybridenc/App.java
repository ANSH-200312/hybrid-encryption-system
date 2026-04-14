package com.hybridenc;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class App {
    public static void main(String[] args) {
        if (System.getenv("SERVICE_API_KEY") == null) {
            System.err.println("FATAL: SERVICE_API_KEY not set");
            System.exit(1);
        }
        SpringApplication.run(App.class, args);
    }
}
