/* Can a C program under Panos read single keys, with and without a timeout?
 *
 * Each test prints "Tn ready" and then waits, however long, for keys, which
 * tools/probe-keys.sh presses. So the probe does not depend on how fast the
 * driver is.
 *
 * T1  OSBYTE 128,255: how many characters wait in the keyboard buffer
 * T2  OSBYTE 129: read keys with a timeout of 1 second, counting timeouts
 * T3  OSBYTE 4,1 and 225,128: cursor and function keys as codes
 * T4  rawkb: read with getc, without RETURN
 * T5  OSBYTE 229,1: ESCAPE as an ordinary key
 * T6  getchar from kb:, as before, to see that line input still works
 */
#include <stdio.h>

extern int OSByte() asm;
extern int BinaryTime() asm;

struct { unsigned int low, high; } now;

int
pr_cs()
{
	BinaryTime(&now);
	return (int)now.low;
}

/* Call OSBYTE and print everything it gives back */
int
pr_fx(label, a, x, y)
char *label;
int a, x, y;
{
	unsigned int r1, r2;
	int cbit, st;

	r1 = r2 = 0xDEAD;
	cbit = -1;
	st = OSByte(&r1, &r2, &cbit, a, x, y);
	printf("%s osbyte %d,%d,%d st %d r1 %x r2 %x c %d\n",
		label, a, x, y, st, r1, r2, cbit);
	return (int)r1;
}

/* How many characters wait in the keyboard buffer: OSBYTE 128, X=255 */
int
pr_waiting()
{
	unsigned int r1, r2;
	int cbit;

	OSByte(&r1, &r2, &cbit, 128, 255, 0);
	return (int)(r1 & 0xFF);
}

/* Read a key with OSBYTE 129, timing out every "cs" centiseconds, until one
 * comes. Print the key, the raw results, how many times it timed out, and the
 * time the last timeout took. */
int
pr_inkey(label, cs)
char *label;
int cs;
{
	unsigned int r1, r2;
	int cbit, st, timeouts, t0, t1, last;

	timeouts = 0;
	last = -1;
	for (;;) {
		t0 = pr_cs();
		st = OSByte(&r1, &r2, &cbit, 129, cs & 0xFF, (cs >> 8) & 0xFF);
		t1 = pr_cs();
		if ((r2 & 0xFF) != 0xFF)
			break;
		timeouts++;
		last = t1 - t0;
		if (timeouts == 200) {
			printf("%s gave up\n", label);
			return -1;
		}
	}
	printf("%s key %d st %d r1 %x r2 %x c %d timeouts %d last %d dt %d\n",
		label, (int)(r1 & 0xFF), st, r1, r2, cbit, timeouts, last, t1 - t0);
	return (int)(r1 & 0xFF);
}

main()
{
	int i, n, ch, t0, t1;
	FILE *kb;

	printf("keys probe\n");

	printf("T1 ready>"); fflush(stdout);		/* driver: "ab" */
	t0 = pr_cs();
	while ((n = pr_waiting()) == 0 && pr_cs() - t0 < 6000)
		;
	t1 = pr_cs();
	while (pr_cs() - t1 < 100)
		;
	printf("T1 waiting %d then %d after %d cs\n", n, pr_waiting(), t1 - t0);
	pr_inkey("T1", 100);
	pr_inkey("T1", 100);

	printf("T2 ready>"); fflush(stdout);		/* driver: c, a pause, d */
	pr_inkey("T2", 100);
	pr_inkey("T2", 100);

	pr_fx("T3", 4, 1, 0);
	pr_fx("T3", 225, 128, 0);
	printf("T3 ready>"); fflush(stdout);		/* driver: up down left right copy f0 f1 */
	for (i = 0; i < 7; i++)
		pr_inkey("T3", 100);
	pr_fx("T3", 4, 0, 0);
	pr_fx("T3", 225, 1, 0);

	kb = fopen("rawkb:", "r");
	printf("T4 fopen %s\n", kb ? "ok" : "failed");
	if (kb) {
		printf("T4 ready>"); fflush(stdout);	/* driver: x y RETURN */
		for (i = 0; i < 3; i++) {
			t0 = pr_cs();
			ch = getc(kb);
			printf("T4 getc %d dt %d\n", ch, pr_cs() - t0);
		}
		fclose(kb);
	}

	pr_fx("T5", 229, 1, 0);
	printf("T5 ready>"); fflush(stdout);		/* driver: ESCAPE */
	pr_inkey("T5", 100);
	pr_fx("T5", 229, 0, 0);

	printf("T6 ready>"); fflush(stdout);		/* driver: "hello" RETURN */
	i = 0;
	while ((ch = getchar()) != '\n' && ch != EOF)
		i++;
	printf("T6 getchar %d chars, then %d\n", i, ch);

	printf("keys done\n");
}
