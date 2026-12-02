import ij.ImagePlus;
import ij.gui.Roi;
import ij.io.Opener;
import ij.io.RoiDecoder;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

/** Cross-check the published example with the native ImageJ decoder and TIFF opener. */
class CheckImageJ {
    public static void main(String[] args) throws Exception {
        ImagePlus image = new Opener().openImage(args[1]);
        if (image == null || image.getWidth() != 12 || image.getHeight() != 9 ||
            image.getBitDepth() != 16) throw new IllegalStateException("invalid TIFF");
        int[] membership = {0, 4, 1, 5, 3, 7};  // example label -> source bitmask
        List<Roi> regions = new ArrayList<>();
        try (ZipFile set = new ZipFile(args[0])) {
            for (ZipEntry entry : Collections.list(set.entries())) {
                byte[] bytes = set.getInputStream(entry).readAllBytes();
                regions.add(new RoiDecoder(bytes, entry.getName()).getRoi());
            }
        }
        int differences = 0;
        for (int y = 0; y < 9; y++) for (int x = 0; x < 12; x++) {
            int nativeMask = 0;
            for (int i = 0; i < regions.size(); i++) {
                if (regions.get(i).contains(x, y)) nativeMask |= 1 << i;
            }
            if (nativeMask != membership[image.getProcessor().get(x, y)]) {
                differences++;
                System.out.println("Boundary difference at (" + x + "," + y + ")");
            }
        }
        System.out.println("ImageJ opened 4 ROIs and a 12x9 16-bit TIFF. Native contains() "
                + "and the documented center rule differ at " + differences + " of 108 pixels.");
    }
}
