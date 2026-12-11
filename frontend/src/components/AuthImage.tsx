import React, { useEffect, useState } from 'react';
import { ImageOff } from 'lucide-react';
import { fetchAuthorizedBlobUrl } from '../services/backendApi';

interface AuthImageProps {
  srcPath: string;
  alt: string;
  className?: string;
}

export const AuthImage: React.FC<AuthImageProps> = ({ srcPath, alt, className = '' }) => {
  const [blobUrl, setBlobUrl] = useState<string>('');
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let active = true;
    let objectUrl = '';

    setFailed(false);
    fetchAuthorizedBlobUrl(srcPath)
      .then((url) => {
        if (!active) {
          URL.revokeObjectURL(url);
          return;
        }
        objectUrl = url;
        setBlobUrl(url);
      })
      .catch(() => {
        if (active) setFailed(true);
      });

    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [srcPath]);

  if (failed) {
    return (
      <div className={`flex items-center justify-center bg-warm-100 text-charcoal-400 ${className}`}>
        <ImageOff className="h-5 w-5" />
      </div>
    );
  }

  if (!blobUrl) {
    return <div className={`animate-pulse bg-warm-100 ${className}`} />;
  }

  return <img src={blobUrl} alt={alt} className={className} />;
};
