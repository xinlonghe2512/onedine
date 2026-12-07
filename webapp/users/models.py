from django.db import models

# Create your models here.

class Role(models.Model):
    accountRoleId = models.AutoField(primary_key=True)
    accountRoleName = models.CharField(max_length=16)
    roleCreationTimestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'Role'

class User(models.Model):
    userId = models.AutoField(primary_key=True)
    userFirstName = models.CharField(max_length=50)
    userLastName = models.CharField(max_length=50)
    userHashedPassword = models.CharField(max_length=72)
    userPasswordSalt = models.CharField(max_length=32)
    userPhoneNumber = models.CharField(max_length=15)
    userEmailAddress = models.EmailField(unique=True, max_length=100)
    userFailedLoginCount = models.IntegerField(default=0)
    userPasswordHistory = models.CharField(max_length=72, null=True, blank=True)
    userPreviousPasswordSalt = models.CharField(max_length=32, null=True, blank=True)
    userCreationTimestamp = models.DateTimeField(auto_now_add=True)
    lastLoginAttemptTimestamp = models.DateTimeField(null=True, blank=True)
    accountRoleId = models.ForeignKey(Role, on_delete=models.CASCADE,db_column='accountRoleId')
    isVerified = models.BooleanField(default=False)
    resetToken = models.CharField(max_length=200, null=True, blank=True)
    resetTokenCreationTimestamp = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'Users'

    def __str__(self):
        return self.userEmailAddress

class UserLogs(models.Model):
    userLogID = models.AutoField(primary_key=True)
    userStatus = models.CharField(max_length=50)
    userLoginTimestamp = models.DateTimeField(auto_now_add=True)
    userId = models.ForeignKey(User, db_column='userId', on_delete=models.CASCADE)

    class Meta:
        db_table = 'UserLogs'

class UserTOTP(models.Model):
    id = models.AutoField(primary_key=True)
    userId = models.ForeignKey(User, db_column='UserID', on_delete=models.CASCADE)
    tOtp = models.IntegerField()
    tOtpCreationTimestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'UserTOTP'

    # def save(self, *args, **kwargs):
    #     # Ensure TOTP is a 6-digit number
    #     if not (100000 <= self.TOTP <= 999999):
    #         raise ValueError("TOTP must be a 6-digit number")
    #     super(UserTOTP, self).save(*args, **kwargs)