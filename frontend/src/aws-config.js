
import { Amplify } from 'aws-amplify';

Amplify.configure({
  Auth: {
    Cognito: {
      userPoolId: 'ap-south-1_zksFUMbHy',
      userPoolClientId: '44nm3u4v5iremmg35633nthvo0',
      loginWith: {
        email: true,
      },
    },
  },
});
