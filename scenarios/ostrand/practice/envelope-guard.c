/* Practice program of Ostrand Space, a hypothetical company for training.
   SYNTHETIC: nothing here is real. The program and the envelope format are INVENTED.
   The format is not a CCSDS frame and not the format of any product.
   It reads one envelope from a file on this computer. It sends nothing.

   Version 1, with the mistake:  gcc -g -O0 -o envelope-guard-1 envelope-guard.c
   Version 2, corrected:         gcc -g -O0 -DCORRECTED -o envelope-guard-2 envelope-guard.c
   For Ghidra, without names:    gcc -O0 -s -o envelope-guard-3 envelope-guard.c

   Envelope: "OE", satellite, zero, number (2), stated size (2), content, seal, checksum.
   The envelope is put at the end of a memory area, so that the mistake stops the program every time. */
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

static unsigned char work[1024];

/* Returns 1 if the envelope may go to the next check, 0 if it is rejected. */
int open_envelope(const unsigned char *envelope, int arrived)
{
    int stated = envelope[6] * 256 + envelope[7];      /* size that the envelope states */
    if (stated > (int)sizeof work)                     /* never more than the work place can hold */
        return 0;
#ifdef CORRECTED
    if (stated != arrived)                             /* the check that was missing */
        return 0;
#endif
    memcpy(work, envelope, stated);                    /* copies as much as the envelope states */
    return 1;
}

int main(int argc, char **argv)
{
    long page = sysconf(_SC_PAGESIZE);
    unsigned char input[1024], *area, *envelope;
    FILE *f = argc == 2 ? fopen(argv[1], "rb") : NULL;
    int n;
    if (!f) { puts("Use: envelope-guard FILE"); return 2; }
    n = (int)fread(input, 1, sizeof input, f);
    fclose(f);
    if (n < 12 || memcmp(input, "OE", 2)) { puts("Not an Ostrand envelope."); return 2; }
    area = mmap(NULL, 2 * page, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (area == MAP_FAILED || mprotect(area + page, page, PROT_NONE)) { puts("No memory."); return 2; }
    envelope = area + page - n;
    memcpy(envelope, input, n);
    printf("Envelope arrived: %d bytes\n", n);
    fflush(stdout);
    puts(open_envelope(envelope, n) ? "Passed to the next check" : "Rejected");
    return 0;
}
