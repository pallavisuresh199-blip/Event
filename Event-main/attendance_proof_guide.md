# Attendance Proof Feature Guide

This guide provides the implementation details for adding an "Attendance Proof" feature to your Event Management System.

## 1. Database Table Structure

Use this SQL to create the table that will store your attendance files:

```sql
CREATE TABLE event_attendance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    activity_id INT NOT NULL,
    file_path VARCHAR(255) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_size INT NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE
);
```

## 2. HTML Form (Multiple Uploads)

Ensure your form has `enctype="multipart/form-data"` and the file input uses name with brackets `[]` and the `multiple` attribute.

```html
<form action="upload_handler.php" method="POST" enctype="multipart/form-data">
    <div class="mb-3">
        <label class="form-label fw-bold">Attach Attendance Proof (Images/PDF)</label>
        <input type="file" name="attendance_files[]" class="form-control" accept=".jpg, .jpeg, .png, .pdf" multiple required>
        <div class="form-text">Max 5MB per file. Supported: JPG, PNG, PDF.</div>
    </div>
    <button type="submit" class="btn btn-primary">Upload proofs</button>
</form>
```

## 3. PHP Backend Upload & Validation

This snippet handles validation (type, size) and saves the files to the database.

```php
<?php
// Configuration
$uploadsDir = 'uploads/attendance/';
$allowedTypes = ['image/jpeg', 'image/png', 'application/pdf'];
$maxSize = 5 * 1024 * 1024; // 5MB

if ($_SERVER['REQUEST_METHOD'] === 'POST' && !empty($_FILES['attendance_files'])) {
    foreach ($_FILES['attendance_files']['name'] as $key => $name) {
        $tmpName = $_FILES['attendance_files']['tmp_name'][$key];
        $size = $_FILES['attendance_files']['size'][$key];
        $type = $_FILES['attendance_files']['type'][$key];
        $error = $_FILES['attendance_files']['error'][$key];

        if ($error === UPLOAD_ERR_OK) {
            // Validate Type
            if (!in_array($type, $allowedTypes)) {
                echo "Error: Invalid file type for $name"; continue;
            }
            // Validate Size
            if ($size > $maxSize) {
                echo "Error: File $name exceeds 5MB limit"; continue;
            }

            // Generate Safe Name and Save
            $ext = pathinfo($name, PATHINFO_EXTENSION);
            $safeName = 'attendance_' . time() . '_' . bin2hex(random_bytes(4)) . '.' . $ext;
            $destPath = $uploadsDir . $safeName;

            if (move_uploaded_file($tmpName, $destPath)) {
                // SQL Insert
                $stmt = $db->prepare("INSERT INTO event_attendance (activity_id, file_path, file_name, file_type, file_size) VALUES (?, ?, ?, ?, ?)");
                $stmt->execute([$event_id, $destPath, $name, $type, $size]);
            }
        }
    }
}
```

## 4. Displaying Uploaded Files

Loop through the records stored in the database.

```php
<?php
$stmt = $db->prepare("SELECT * FROM event_attendance WHERE activity_id = ?");
$stmt->execute([$event_id]);
$proofs = $stmt->fetchAll();

foreach ($proofs as $proof) {
    echo '<div class="attendance-item">';
    if (strpos($proof['file_type'], 'image') !== false) {
        echo '<img src="' . $proof['file_path'] . '" class="img-thumbnail" style="width: 200px;">';
    } else {
        echo '<a href="' . $proof['file_path'] . '" target="_blank">View PDF (' . $proof['file_name'] . ')</a>';
    }
    echo '<a href="' . $proof['file_path'] . '" download class="btn btn-sm btn-outline-primary ml-2">Download</a>';
    echo '</div>';
}
?>
```
