/* Consumidor público: duas transferências simultâneas com o loop multi/poll. */
#include <curl/curl.h>
#include <stdio.h>

static size_t count_body(char *data, size_t size, size_t nmemb, void *opaque) {
    size_t bytes = size * nmemb;
    (void)data;
    *(size_t *)opaque += bytes;
    return bytes;
}

int main(int argc, char **argv) {
    CURL *easy[2] = {NULL, NULL};
    size_t bytes[2] = {0, 0};
    int attached = 0, running = 0, messages = 0, done = 0, rc = 1;
    if (argc != 2 || curl_global_init(CURL_GLOBAL_DEFAULT)) return 1;
    CURLM *multi = curl_multi_init();
    if (!multi) goto finish;
    for (int i = 0; i < 2; i++) {
        easy[i] = curl_easy_init();
        if (!easy[i] || curl_easy_setopt(easy[i], CURLOPT_URL, argv[1]) ||
            curl_easy_setopt(easy[i], CURLOPT_TIMEOUT, 5L) ||
            curl_easy_setopt(easy[i], CURLOPT_WRITEFUNCTION, count_body) ||
            curl_easy_setopt(easy[i], CURLOPT_WRITEDATA, &bytes[i]) ||
            curl_multi_add_handle(multi, easy[i])) goto finish;
        attached++;
    }
    do {
        if (curl_multi_perform(multi, &running)) goto finish;
        if (running && curl_multi_poll(multi, NULL, 0, 1000, NULL)) goto finish;
    } while (running);
    CURLMsg *msg;
    while ((msg = curl_multi_info_read(multi, &messages))) {
        if (msg->msg == CURLMSG_DONE) {
            long status = 0;
            if (msg->data.result != CURLE_OK ||
                curl_easy_getinfo(msg->easy_handle, CURLINFO_RESPONSE_CODE, &status) ||
                status != 200) goto finish;
            done++;
        }
    }
    printf("%d %zu %zu\n", done, bytes[0], bytes[1]);
    rc = done == 2 ? 0 : 1;
finish:
    for (int i = 0; i < attached; i++) curl_multi_remove_handle(multi, easy[i]);
    for (int i = 0; i < 2; i++) if (easy[i]) curl_easy_cleanup(easy[i]);
    if (multi) curl_multi_cleanup(multi);
    curl_global_cleanup();
    return rc;
}
