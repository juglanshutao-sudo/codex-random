package demo;

import org.junit.Test;
import static org.junit.Assert.*;

public class ContractTest {
    private static int attempt;

    @Test public void recovers() {
        assertTrue("second attempt will succeed", ++attempt >= 2);
    }

    @Test public void exhausts() {
        fail("allocator unavailable");
    }

    @Test public void stable() {
        assertEquals(15, 9 + 6);
    }
}
