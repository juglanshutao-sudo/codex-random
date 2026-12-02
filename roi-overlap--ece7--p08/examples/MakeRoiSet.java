import ij.gui.PolygonRoi;
import ij.gui.Roi;
import ij.io.RoiEncoder;
import java.nio.file.*;
import java.util.zip.*;

/** Original 12 by 9 teaching field. Uses ImageJ's own binary encoder. */
class MakeRoiSet {
    public static void main(String[] args) throws Exception {
        Path dir = Path.of(args[0]);
        Files.createDirectories(dir);
        Roi[] regions = {
            new Roi(-1, 1, 10, 7),
            new PolygonRoi(new int[]{1, 8, 8, 5, 5, 1},
                new int[]{2, 2, 7, 7, 5, 5}, 6, Roi.POLYGON),
            new PolygonRoi(new int[]{3, 10, 3}, new int[]{0, 0, 7}, 3, Roi.POLYGON),
            new Roi(13, 3, 2, 2)
        };
        String[] members = {"01-field", "02-outline", "03-wedge", "04-outside"};
        String[] names = {"视野 A", "复核轮廓", "复核轮廓", "画布外"};
        try (ZipOutputStream set = new ZipOutputStream(Files.newOutputStream(dir.resolve("RoiSet.zip")))) {
            for (int i = 0; i < regions.length; i++) {
                regions[i].setName(names[i]);
                byte[] data = RoiEncoder.saveAsByteArray(regions[i]);
                ZipEntry entry = new ZipEntry(members[i] + ".roi");
                entry.setTime(315532800000L);
                set.putNextEntry(entry);
                set.write(data);
                set.closeEntry();
                if (i == 2) Files.write(dir.resolve("wedge.roi"), data);
            }
        }
    }
}
