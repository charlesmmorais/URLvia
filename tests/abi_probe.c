/* Consumidor de referência. Compilar uma vez contra os cabeçalhos originais. */
#include <curl/curl.h>
#include <stdio.h>
#include <stdlib.h>

static size_t count_bytes(char *data, size_t size, size_t count, void *context) {
    size_t bytes = size * count;
    (void)data;
    *(size_t *)context += bytes;
    return bytes;
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    if (curl_global_init(CURL_GLOBAL_DEFAULT) != CURLE_OK) return 1;
    CURL *easy = curl_easy_init();
    long status = 0;
    size_t bytes = 0;
    int success = easy &&
        curl_easy_setopt(easy, CURLOPT_URL, argv[1]) == CURLE_OK &&
        curl_easy_setopt(easy, CURLOPT_TIMEOUT, 5L) == CURLE_OK &&
        curl_easy_setopt(easy, CURLOPT_WRITEFUNCTION, count_bytes) == CURLE_OK &&
        curl_easy_setopt(easy, CURLOPT_WRITEDATA, &bytes) == CURLE_OK &&
        curl_easy_perform(easy) == CURLE_OK &&
        curl_easy_getinfo(easy, CURLINFO_RESPONSE_CODE, &status) == CURLE_OK;
    if (success) printf("%ld %zu\n", status, bytes);
    if (easy) curl_easy_cleanup(easy);
    curl_global_cleanup();
    return success ? EXIT_SUCCESS : EXIT_FAILURE;
}
