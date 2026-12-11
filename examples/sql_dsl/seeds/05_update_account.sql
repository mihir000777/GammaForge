UPDATE accounts SET status = 'locked' WHERE failed_attempts >= 5 ;
